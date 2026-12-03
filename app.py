
import os
import csv
import io
import sqlite3
import secrets

from datetime import datetime
from zoneinfo import ZoneInfo
from functools import wraps

from flask import (
    Flask, render_template, request, redirect,
    url_for, session, flash, jsonify, Response,
    abort
)
from flask_wtf.csrf import CSRFProtect


app = Flask(__name__)

app.secret_key = os.environ.get(
    "SECRET_KEY", "local-development-change-this-secret"
)

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

csrf = CSRFProtect(app)

DB_PATH = os.environ.get("DB_PATH", "ecommerce.db")
ADMIN_PIN = os.environ.get("ADMIN_PIN", "1234")
INDIA_TZ = ZoneInfo("Asia/Kolkata")


# --------------------------------------------------
# DATABASE
# --------------------------------------------------

PRODUCTS = [
    ("Wireless Headphones", "Electronics", 1499,
     "🎧", "Comfortable wireless headphones for everyday use.", 30),

    ("Smart Watch", "Electronics", 2299,
     "⌚", "Track your daily activity with a smart watch.", 25),

    ("Bluetooth Speaker", "Electronics", 1199,
     "🔊", "Portable speaker for music and entertainment.", 20),

    ("Laptop Backpack", "Fashion", 899,
     "🎒", "Everyday backpack with laptop storage.", 40),

    ("Running Shoes", "Fashion", 1799,
     "👟", "Comfortable shoes for walking and running.", 25),

    ("Classic T-Shirt", "Fashion", 499,
     "👕", "Simple everyday cotton-style T-shirt.", 50),

    ("Desk Lamp", "Home", 699,
     "💡", "Modern lamp for your study or work desk.", 30),

    ("Coffee Mug", "Home", 299,
     "☕", "Reusable mug for your favourite drinks.", 60),

    ("Water Bottle", "Home", 399,
     "🥤", "Reusable bottle for everyday hydration.", 45),

    ("Programming Book", "Books", 599,
     "📘", "A beginner-friendly programming learning book.", 35),

    ("Notebook Set", "Books", 249,
     "📚", "Notebooks for study and daily planning.", 50),

    ("Wireless Mouse", "Electronics", 649,
     "🖱️", "Wireless mouse for work and study.", 30),
]


def connect_db():
    db = sqlite3.connect(DB_PATH, timeout=20)
    db.row_factory = sqlite3.Row
    return db


def initialize_db():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                category TEXT NOT NULL,
                price REAL NOT NULL,
                emoji TEXT NOT NULL,
                description TEXT NOT NULL,
                stock INTEGER NOT NULL DEFAULT 0,
                active INTEGER NOT NULL DEFAULT 1
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                customer_name TEXT NOT NULL,
                email TEXT NOT NULL,
                phone TEXT NOT NULL,
                address TEXT NOT NULL,
                total REAL NOT NULL,
                status TEXT NOT NULL DEFAULT 'Placed',
                created_at TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS order_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id INTEGER NOT NULL,
                product_id INTEGER NOT NULL,
                product_name TEXT NOT NULL,
                price REAL NOT NULL,
                quantity INTEGER NOT NULL,
                FOREIGN KEY(order_id) REFERENCES orders(id)
            )
        """)

        count = db.execute(
            "SELECT COUNT(*) FROM products"
        ).fetchone()[0]

        if count == 0:
            db.executemany("""
                INSERT INTO products
                (name, category, price, emoji, description, stock)
                VALUES (?, ?, ?, ?, ?, ?)
            """, PRODUCTS)


initialize_db()


def now_ist():
    return datetime.now(INDIA_TZ).strftime("%Y-%m-%d %H:%M:%S")


def get_product(product_id):
    with connect_db() as db:
        return db.execute("""
            SELECT * FROM products
            WHERE id = ? AND active = 1
        """, (product_id,)).fetchone()


def get_cart_items():
    cart = session.get("cart", {})
    items = []
    total = 0

    with connect_db() as db:
        for product_id, quantity in cart.items():
            product = db.execute("""
                SELECT * FROM products
                WHERE id = ? AND active = 1
            """, (product_id,)).fetchone()

            if product and int(quantity) > 0:
                subtotal = product["price"] * int(quantity)

                items.append({
                    "id": product["id"],
                    "name": product["name"],
                    "emoji": product["emoji"],
                    "price": product["price"],
                    "quantity": int(quantity),
                    "stock": product["stock"],
                    "subtotal": subtotal
                })

                total += subtotal

    return items, total


def cart_count():
    return sum(
        int(quantity)
        for quantity in session.get("cart", {}).values()
    )


@app.context_processor
def inject_cart_count():
    return {"cart_count": cart_count()}


# --------------------------------------------------
# RECOMMENDATION ENGINE
# --------------------------------------------------

def recommend_products(selected_category=None, limit=4):
    with connect_db() as db:
        if selected_category:
            rows = db.execute("""
                SELECT * FROM products
                WHERE active = 1 AND stock > 0
                AND category = ?
                ORDER BY id DESC
                LIMIT ?
            """, (selected_category, limit)).fetchall()
        else:
            rows = db.execute("""
                SELECT * FROM products
                WHERE active = 1 AND stock > 0
                ORDER BY id DESC
                LIMIT ?
            """, (limit,)).fetchall()

    return rows


# --------------------------------------------------
# HOME AND PRODUCT SEARCH
# --------------------------------------------------

@app.route("/")
def home():
    search = request.args.get("q", "").strip()[:80]
    category = request.args.get("category", "").strip()[:40]

    query = """
        SELECT * FROM products
        WHERE active = 1 AND stock > 0
    """
    params = []

    if search:
        query += " AND (name LIKE ? OR description LIKE ?)"
        params.extend([f"%{search}%", f"%{search}%"])

    if category:
        query += " AND category = ?"
        params.append(category)

    query += " ORDER BY id DESC"

    with connect_db() as db:
        products = db.execute(query, params).fetchall()

        categories = db.execute("""
            SELECT DISTINCT category
            FROM products
            WHERE active = 1
            ORDER BY category
        """).fetchall()

    recommendations = recommend_products(
        category if category else None
    )

    return render_template(
        "index.html",
        products=products,
        categories=categories,
        selected_category=category,
        search=search,
        recommendations=recommendations
    )


# --------------------------------------------------
# CART
# --------------------------------------------------

@app.route("/add-to-cart/<int:product_id>", methods=["POST"])
def add_to_cart(product_id):
    product = get_product(product_id)

    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("home"))

    if product["stock"] <= 0:
        flash("This product is out of stock.", "error")
        return redirect(url_for("home"))

    cart = session.get("cart", {})
    key = str(product_id)
    current_quantity = int(cart.get(key, 0))

    if current_quantity >= product["stock"]:
        flash("Maximum available stock reached.", "error")
    else:
        cart[key] = current_quantity + 1
        session["cart"] = cart
        flash("Product added to cart!", "success")

    return redirect(request.referrer or url_for("home"))


@app.route("/cart")
def cart():
    items, total = get_cart_items()
    return render_template(
        "cart.html",
        items=items,
        total=total
    )


@app.route("/update-cart", methods=["POST"])
def update_cart():
    product_id = request.form.get("product_id", "")
    quantity_text = request.form.get("quantity", "")

    try:
        quantity = int(quantity_text)
        product_id = str(int(product_id))
    except (ValueError, TypeError):
        flash("Invalid quantity.", "error")
        return redirect(url_for("cart"))

    product = get_product(int(product_id))

    if not product:
        flash("Product not found.", "error")
        return redirect(url_for("cart"))

    cart = session.get("cart", {})

    if quantity <= 0:
        cart.pop(product_id, None)
    elif quantity <= product["stock"]:
        cart[product_id] = quantity
    else:
        flash("Requested quantity is not available.", "error")

    session["cart"] = cart
    return redirect(url_for("cart"))


@app.route("/remove-from-cart/<int:product_id>", methods=["POST"])
def remove_from_cart(product_id):
    cart = session.get("cart", {})
    cart.pop(str(product_id), None)
    session["cart"] = cart

    flash("Product removed from cart.", "success")
    return redirect(url_for("cart"))


# --------------------------------------------------
# CHECKOUT AND ORDER PLACEMENT
# --------------------------------------------------

@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    items, total = get_cart_items()

    if not items:
        flash("Your cart is empty.", "error")
        return redirect(url_for("home"))

    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        phone = request.form.get("phone", "").strip()
        address = request.form.get("address", "").strip()

        if not all([name, email, phone, address]):
            flash("Please complete all checkout fields.", "error")
            return render_template(
                "checkout.html", items=items, total=total
            )

        if len(name) > 100 or len(email) > 150:
            flash("Name or email is too long.", "error")
            return render_template(
                "checkout.html", items=items, total=total
            )

        if len(phone) > 20 or len(address) > 500:
            flash("Phone or address is too long.", "error")
            return render_template(
                "checkout.html", items=items, total=total
            )

        if "@" not in email or "." not in email.rsplit("@", 1)[-1]:
            flash("Enter a valid email address.", "error")
            return render_template(
                "checkout.html", items=items, total=total
            )

        cart_data = session.get("cart", {})

        try:
            with connect_db() as db:
                db.execute("BEGIN IMMEDIATE")

                fresh_items = []
                order_total = 0

                for product_id, quantity in cart_data.items():
                    quantity = int(quantity)

                    product = db.execute("""
                        SELECT * FROM products
                        WHERE id = ? AND active = 1
                    """, (int(product_id),)).fetchone()

                    if not product or quantity <= 0:
                        raise ValueError("A product is no longer available.")

                    if quantity > product["stock"]:
                        raise ValueError(
                            f"Not enough stock for {product['name']}."
                        )

                    subtotal = product["price"] * quantity
                    order_total += subtotal

                    fresh_items.append({
                        "id": product["id"],
                        "name": product["name"],
                        "price": product["price"],
                        "quantity": quantity
                    })

                cursor = db.execute("""
                    INSERT INTO orders
                    (customer_name, email, phone, address,
                     total, status, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (
                    name, email, phone, address,
                    order_total, "Placed", now_ist()
                ))

                order_id = cursor.lastrowid

                for item in fresh_items:
                    db.execute("""
                        INSERT INTO order_items
                        (order_id, product_id, product_name, price, quantity)
                        VALUES (?, ?, ?, ?, ?)
                    """, (
                        order_id,
                        item["id"],
                        item["name"],
                        item["price"],
                        item["quantity"]
                    ))

                    db.execute("""
                        UPDATE products
                        SET stock = stock - ?
                        WHERE id = ? AND stock >= ?
                    """, (
                        item["quantity"],
                        item["id"],
                        item["quantity"]
                    ))

                session["cart"] = {}
                session["last_order_id"] = order_id

            return redirect(url_for(
                "order_confirmation", order_id=order_id
            ))

        except ValueError as error:
            flash(str(error), "error")
            return redirect(url_for("cart"))

        except sqlite3.Error:
            app.logger.exception("Order placement failed")
            flash("Unable to place order. Please try again.", "error")
            return redirect(url_for("checkout"))

    return render_template(
        "checkout.html",
        items=items,
        total=total
    )


@app.route("/order/<int:order_id>")
def order_confirmation(order_id):
    if session.get("last_order_id") != order_id:
        abort(404)

    with connect_db() as db:
        order = db.execute("""
            SELECT * FROM orders WHERE id = ?
        """, (order_id,)).fetchone()

        order_items = db.execute("""
            SELECT * FROM order_items WHERE order_id = ?
        """, (order_id,)).fetchall()

    if not order:
        abort(404)

    return render_template(
        "order.html",
        order=order,
        order_items=order_items
    )


# --------------------------------------------------
# ADMIN
# --------------------------------------------------

def admin_required(function):
    @wraps(function)
    def wrapper(*args, **kwargs):
        if not session.get("admin_logged_in"):
            return redirect(url_for("admin"))
        return function(*args, **kwargs)
    return wrapper


@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        pin = request.form.get("pin", "")

        if secrets.compare_digest(pin, ADMIN_PIN):
            session["admin_logged_in"] = True
            return redirect(url_for("admin_dashboard"))

        flash("Incorrect admin PIN.", "error")

    return render_template("admin.html", logged_in=False)


@app.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    with connect_db() as db:
        orders = db.execute("""
            SELECT * FROM orders
            ORDER BY id DESC
            LIMIT 200
        """).fetchall()

        products = db.execute("""
            SELECT * FROM products
            ORDER BY id DESC
        """).fetchall()

        stats = {
            "orders": db.execute(
                "SELECT COUNT(*) FROM orders"
            ).fetchone()[0],

            "revenue": db.execute(
                "SELECT COALESCE(SUM(total), 0) FROM orders"
            ).fetchone()[0],

            "products": db.execute(
                "SELECT COUNT(*) FROM products WHERE active = 1"
            ).fetchone()[0]
        }

    return render_template(
        "admin.html",
        logged_in=True,
        orders=orders,
        products=products,
        stats=stats
    )


@app.route("/admin/logout", methods=["POST"])
@admin_required
def admin_logout():
    session.pop("admin_logged_in", None)
    flash("Admin logged out.", "success")
    return redirect(url_for("admin"))


@app.route("/admin/order-status/<int:order_id>", methods=["POST"])
@admin_required
def update_order_status(order_id):
    status = request.form.get("status", "")

    allowed = {"Placed", "Processing", "Shipped", "Delivered", "Cancelled"}

    if status not in allowed:
        abort(400)

    with connect_db() as db:
        db.execute("""
            UPDATE orders SET status = ?
            WHERE id = ?
        """, (status, order_id))

    flash("Order status updated.", "success")
    return redirect(url_for("admin_dashboard"))


@app.route("/admin/export")
@admin_required
def admin_export():
    with connect_db() as db:
        rows = db.execute("""
            SELECT id, customer_name, email, phone,
                   address, total, status, created_at
            FROM orders ORDER BY id DESC
        """).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Order ID", "Customer", "Email", "Phone",
        "Address", "Total INR", "Status", "Created At IST"
    ])

    for row in rows:
        writer.writerow(tuple(row))

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=ecommerce-orders.csv"
        }
    )


# --------------------------------------------------
# API AND HEALTH
# --------------------------------------------------

@app.route("/api/recommendations")
def api_recommendations():
    category = request.args.get("category", "").strip()[:40]
    products = recommend_products(category or None)

    return jsonify([
        {
            "id": p["id"],
            "name": p["name"],
            "category": p["category"],
            "price": p["price"],
            "emoji": p["emoji"]
        }
        for p in products
    ])


@app.route("/health")
def health():
    try:
        with connect_db() as db:
            db.execute("SELECT 1")

        return jsonify({
            "status": "healthy",
            "project": "AI E-Commerce",
            "timezone": "Asia/Kolkata",
            "current_time": now_ist()
        })

    except sqlite3.Error:
        return jsonify({"status": "unhealthy"}), 500


@app.errorhandler(413)
def request_too_large(error):
    return jsonify({"error": "Request too large"}), 413


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
  )
  
