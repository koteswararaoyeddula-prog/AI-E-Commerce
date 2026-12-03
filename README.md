ShopAI - AI E-Commerce Platform

A responsive e-commerce demo built using Python Flask, SQLite, HTML, CSS and JavaScript.

Live Demo

Website: https://ai-e-commerce-iqpy.onrender.com

GitHub Repository: https://github.com/koteswararaoyeddula-prog/AI-E-Commerce

Clone Repository

Clone this project using Git:

git clone https://github.com/koteswararaoyeddula-prog/AI-E-Commerce.git

Open the project folder:

cd AI-E-Commerce

Features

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

Run Locally

Install Python dependencies:

pip install -r requirements.txt

Run:

python app.py

Open in your browser:

http://127.0.0.1:5000

Render Deployment

Build Command:

pip install -r requirements.txt

Start Command:

gunicorn app:app

Live Deployment:

https://ai-e-commerce-iqpy.onrender.com

Environment Variables

Configure these variables in Render:

SECRET_KEY = A long random secret
ADMIN_PIN = Your own private admin PIN
DB_PATH = ecommerce.db

Application Routes

- "/" - Store homepage
- "/cart" - Shopping cart
- "/checkout" - Checkout
- "/admin" - Admin login
- "/admin/dashboard" - Admin dashboard
- "/admin/export" - Orders CSV
- "/api/recommendations" - Product recommendations
- "/health" - Health check

Technology Stack

- Python
- Flask
- SQLite
- HTML5
- CSS3
- JavaScript
- Bootstrap-style responsive design
- Gunicorn
- Render

Important

This is an educational e-commerce prototype.

- It does not process real payments.
- Product recommendations use rule-based logic.
- Do not use real customer data or expose demo admin credentials in a public production deployment.
- For permanent data storage, configure PostgreSQL or another persistent database.

Project Status

Deployment: Live

Backend Health: Healthy

Timezone: Asia/Kolkata

Platform: Render

---

Developed as Project 04 – AI E-Commerce.
