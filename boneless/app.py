from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
from datetime import datetime
from openpyxl import Workbook

app = Flask(__name__)
app.secret_key = "secret123"

# =========================
# DATABASE
# =========================
def get_db():
    return sqlite3.connect("orders.db")

def create_tables():
    conn = get_db()
    cur = conn.cursor()

    # PRODUCTS
    cur.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            price TEXT
        )
    """)

    # SUBSCRIPTIONS
    cur.execute("""
        CREATE TABLE IF NOT EXISTS subscriptions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            duration TEXT,
            quantity TEXT,
            price TEXT
        )
    """)

    # ORDERS
    cur.execute("""
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            phone TEXT,
            product TEXT,
            plan TEXT,
            address TEXT,
            price TEXT,
            status TEXT DEFAULT 'Pending',
            created_at TEXT
        )
    """)

    conn.commit()
    conn.close()

create_tables()

# =========================
# CUSTOMER PAGES
# =========================
@app.route("/")
def home():
    return render_template("index.html")

@app.route("/products")
def products():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()
    conn.close()
    return render_template("products.html", products=products)

@app.route("/subscription")
def subscription():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM subscriptions")
    subs = cur.fetchall()
    conn.close()
    return render_template("subscription.html", subs=subs)

@app.route("/contact")
def contact():
    return render_template("contact.html")

# =========================
# PRODUCT ORDER
# =========================
@app.route("/order", methods=["GET", "POST"])
def order():
    if request.method == "POST":
        conn = get_db()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO orders
            (name, phone, product, plan, address, price, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form["name"],
            request.form["phone"],
            request.form["product"],
            None,
            request.form["address"],
            request.form["price"],
            "Pending",
            datetime.now().strftime("%d %b %Y, %I:%M %p")
        ))

        conn.commit()
        conn.close()
        return redirect("/order-success")

    return render_template("order.html")

# =========================
# SUBSCRIPTION ORDER
# =========================
@app.route("/order1", methods=["GET", "POST"])
def order1():
    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM subscriptions")
    subs = cur.fetchall()

    if request.method == "POST":
        cur.execute("""
            INSERT INTO orders
            (name, phone, product, plan, address, price, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form["name"],
            request.form["phone"],
            None,
            request.form["plan"],
            request.form["address"],
            request.form["price"],
            "Pending",
            datetime.now().strftime("%d %b %Y, %I:%M %p")
        ))

        conn.commit()
        conn.close()
        return redirect("/order-success")

    conn.close()
    return render_template("order1.html", subs=subs)

@app.route("/order-success")
def order_success():
    return render_template("order_success.html")

# =========================
# ADMIN LOGIN
# =========================
@app.route("/admin", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        if request.form["username"] == "admin" and request.form["password"] == "1234":
            session["admin"] = True
            return redirect("/admin/dashboard")
    return render_template("admin_login.html")

@app.route("/admin/logout")
def admin_logout():
    session.clear()
    return redirect("/admin")

# =========================
# ADMIN DASHBOARD
# =========================
@app.route("/admin/dashboard")
def admin_dashboard():
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()

    cur.execute("""
        SELECT *
        FROM orders
        WHERE product IS NOT NULL
        ORDER BY 
            CASE status WHEN 'Pending' THEN 1 ELSE 2 END,
            created_at DESC
    """)
    product_orders = cur.fetchall()

    cur.execute("""
        SELECT *
        FROM orders
        WHERE plan IS NOT NULL
        ORDER BY 
            CASE status WHEN 'Pending' THEN 1 ELSE 2 END,
            created_at DESC
    """)
    subscription_orders = cur.fetchall()

    conn.close()

    return render_template(
        "admin_dashboard.html",
        product_orders=product_orders,
        subscription_orders=subscription_orders
    )

# =========================
# UPDATE STATUS
# =========================
@app.route("/admin/update-status/<int:id>/<status>")
def update_status(id, status):
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("UPDATE orders SET status=? WHERE id=?", (status, id))
    conn.commit()
    conn.close()
    return redirect("/admin/dashboard")

# =========================
# DELETE ORDER
# =========================
@app.route("/admin/delete-order/<int:id>")
def delete_order(id):
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM orders WHERE id=?", (id,))
    conn.commit()
    conn.close()
    return redirect("/admin/dashboard")

# =========================
# EXPORT ORDERS
# =========================
@app.route("/admin/export-orders")
def export_orders():
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM orders")
    orders = cur.fetchall()
    conn.close()

    wb = Workbook()
    ws = wb.active
    ws.append(["ID","Name","Phone","Product","Plan","Address","Price","Status","Order Time"])

    for o in orders:
        ws.append(o)

    file = "orders.xlsx"
    wb.save(file)
    return send_file(file, as_attachment=True)

# =========================
# ADMIN PRODUCTS
# =========================
@app.route("/admin/products", methods=["GET", "POST"])
def admin_products():
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()

    # ADD PRODUCT
    if request.method == "POST":
        cur.execute(
            "INSERT INTO products (name, price) VALUES (?, ?)",
            (request.form["name"], request.form["price"])
        )
        conn.commit()

    # FETCH PRODUCTS
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()
    conn.close()

    return render_template("admin_products.html", products=products)


@app.route("/admin/delete-product/<int:id>")
def delete_product(id):
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM products WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin/products")


@app.route("/admin/edit-product/<int:id>", methods=["GET", "POST"])
def edit_product(id):
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()

    if request.method == "POST":
        cur.execute(
            "UPDATE products SET name=?, price=? WHERE id=?",
            (request.form["name"], request.form["price"], id)
        )
        conn.commit()
        conn.close()
        return redirect("/admin/products")

    cur.execute("SELECT * FROM products WHERE id=?", (id,))
    product = cur.fetchone()
    conn.close()

    return render_template("edit_product.html", product=product)

# =========================
# ADMIN SUBSCRIPTIONS
# =========================
@app.route("/admin/subscriptions", methods=["GET", "POST"])
def admin_subscriptions():
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()

    # ADD SUBSCRIPTION
    if request.method == "POST":
        cur.execute("""
            INSERT INTO subscriptions (name, duration, quantity, price)
            VALUES (?, ?, ?, ?)
        """, (
            request.form["name"],
            request.form["duration"],
            request.form["quantity"],
            request.form["price"]
        ))
        conn.commit()

    # FETCH SUBSCRIPTIONS
    cur.execute("SELECT * FROM subscriptions")
    subs = cur.fetchall()
    conn.close()

    return render_template("admin_subscriptions.html", subs=subs)


@app.route("/admin/delete-subscription/<int:id>")
def delete_subscription(id):
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()
    cur.execute("DELETE FROM subscriptions WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/admin/subscriptions")


@app.route("/admin/edit-subscription/<int:id>", methods=["GET", "POST"])
def edit_subscription(id):
    if not session.get("admin"):
        return redirect("/admin")

    conn = get_db()
    cur = conn.cursor()

    if request.method == "POST":
        cur.execute("""
            UPDATE subscriptions
            SET name=?, duration=?, quantity=?, price=?
            WHERE id=?
        """, (
            request.form["name"],
            request.form["duration"],
            request.form["quantity"],
            request.form["price"],
            id
        ))
        conn.commit()
        conn.close()
        return redirect("/admin/subscriptions")

    cur.execute("SELECT * FROM subscriptions WHERE id=?", (id,))
    sub = cur.fetchone()
    conn.close()

    return render_template("edit_subscription.html", sub=sub)

# =========================
# RUN APP
# =========================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
