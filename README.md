
# ShopAI - AI E-Commerce Platform

A responsive e-commerce demo built using Python Flask, SQLite, HTML, CSS and JavaScript.

## Features

- Product catalog
- Product search
- Category filtering
- Shopping cart
- Quantity management
- Checkout form
- Order confirmation
- SQLite database
- Rule-based product recommendations
- Admin dashboard
- Order status management
- CSV order export
- IST timestamps
- CSRF-protected forms
- Responsive mobile and desktop UI

## Run locally

Install Python dependencies:

    pip install -r requirements.txt

Run:

    python app.py

Open:

    http://127.0.0.1:5000

## Render deployment

Build command:

    pip install -r requirements.txt

Start command:

    gunicorn app:app

## Environment variables

SECRET_KEY = A long random secret
ADMIN_PIN = Your own admin PIN
DB_PATH = ecommerce.db

## Routes

- / - Store homepage
- /cart - Shopping cart
- /checkout - Checkout
- /admin - Admin login
- /admin/dashboard - Admin dashboard
- /admin/export - Orders CSV
- /api/recommendations - Product recommendations
- /health - Health check

## Important

This is an educational e-commerce prototype.

It does not process real payments.
Product recommendations use rule-based logic.
Do not use real customer data or expose the demo
admin credentials in a public production deployment.

For permanent data storage, configure PostgreSQL
or another persistent database.
