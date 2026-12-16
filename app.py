# Created at 20:48 on 16/12/2026
# Created by William Nutter, Jamie Smith
#
# App.py Usecase:
# App.py is responsible for the backend of the flask
# web application, being the core of the site.

import csv
import io
from re import M
import sqlite3
from flask import Flask, Response, render_template, request, redirect, url_for, flash
from database import get_db, init_db
from datetime import datetime

app = Flask(__name__)
app.secret_key = "Development-Key-Change-In-Production"

init_db()

@app.route("/")
def index():
    conn = get_db()

    search = request.args.get("q", "").strip()
    low_stock_only = request.args.get("low_stock") == "1"

    query = "SELECT * FROM products WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR sku LIKE ? OR category LIKE ?)"
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])

    if low_stock_only:
        query += " AND current_stock <= reorder_level"

    query += " ORDER BY name ASC"
    products = conn.execute(query, params).fetchall()

    recent_movements = conn.execute("""
        SELECT m.*, p.name AS product_name, p.sku
        FROM stock_movements m
        JOIN products p ON m.product_id = p.id
        ORDER BY m.created_at DESC
        LIMIT 10
    """).fetchall()

    stats = conn.execute("""
        SELECT
            COUNT(*) AS total_products,
            COALESCE(SUM(current_stock), 0) AS total_units,
            COALESCE(SUM(current_stock * unit_cost), 0) AS total_valuation,
            COALESCE(SUM(CASE WHEN current_stock <= reorder_level THEN 1 ELSE 0 END), 0) AS low_stock_count
        FROM products
    """).fetchone()

    conn.close()
    return render_template(
        "index.html",
        products=products,
        recent_movements=recent_movements,
        stats=stats,
        search=search,
        low_stock_only=low_stock_only,
    )

@app.route("/products/add", methods=["POST"])
def add_product():
    sku = request.form.get("sku", "").strip().upper()
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "General").strip() or "General"
    unit_cost = float(request.form.get("unit_cost") or 0)
    sell_price = float(request.form.get("sell_price") or 0)
    reorder_level = int(request.form.get("reorder_level") or 5)
    initial_stock = int(request.form.get("initial_stock") or 0)

    if not sku or not name:
        flash("SKU and Product Name are Required.", "error")
        return redirect(url_for("index"))

    conn = get_db()
    try:
        cursor = conn.cursor()
        cursor.execute(
            """
            INSERT INTO products (sku, name, category, unit_cost, sell_price, reorder_level, current_stock)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (sku, name, category, unit_cost, sell_price, reorder_level, initial_stock),
        )
        product_id = cursor.lastrowid

        if initial_stock > 0:
            cursor.execute(
                """
                INSERT INTO stock_movements (product_id, change_amount, movement_type, reference)
                VALUES (?, ?, 'IN', 'Opening Stock')
                """,
                (product_id, initial_stock),
            )

        conn.commit()
        flash(f"Added {name} ({sku}).", "success")

    except sqlite3.IntegrityError:
        conn.rollback()
        flash(f"A product with SKU '{sku}' already exists.", "error")
    finally:
        conn.close()

    return redirect(url_for("index"))

@app.route("/stock/move", methods=["POST"])
def move_stock():
    product_id = request.form.get("product_id", type=int)
    movement_type = request.form.get("movement_type", "").upper()
    quantity = request.form.get("quantity", type=int)
    reference = request.form.get("reference", "").strip()

    if not product_id or quantity is None or quantity <= 0:
        flash("Please enter a valid quantity greater than 0.", "error")
        return redirect(url_for("index"))

    conn = get_db()
    product = conn.execute("SELECT * FROM products WHERE id = ?", (product_id,)).fetchone()

    if not product:
        conn.close()
        flash("Product not found", "error")
        return redirect(url_for("index"))

    if movement_type == "IN":
        delta = quantity
        new_stock = product["current_stock"] + delta
    elif movement_type == "OUT":
        if product["current_stock"] < quantity:
            conn.close()
            flash(f"Not enough stock for {product['name']} (Available: {product['current_stock']}).", "error")
            return redirect(url_for("index"))
        delta = -quantity
        new_stock = product["current_stock"] + delta
    elif movement_type == "ADJUST":
        delta = quantity - product["current_stock"]
        new_stock = quantity
    else:
        conn.close()
        flash("Invalid movement type.", "error")
        return redirect(url_for("index"))

    try:
        conn.execute(
            "UPDATE products SET current_stock = ? WHERE id = ?",
            (new_stock, product_id)
        )
        conn.execute(
            """
            INSERT INTO stock_movements (product_id, change_amount, movement_type, reference)
            VALUES (?, ?, ?, ?)
            """,
            (product_id, delta, movement_type, reference or None),
        )
        conn.commit()
        flash(f"Update {product['name']} stock to {new_stock}.", "success")
    except Exception as e:
        conn.rollback()
        flash(f"Database erro: {e}", "error")
    finally:
        conn.close()

    return redirect(url_for("index"))

@app.route("/export/products/csv", methods=["GET"])
def export_csv():
    conn = get_db()

    search = request.args.get("q", "").strip()
    low_stock_only = request.args.get("low_stock") == "1"

    query = "SELECT * FROM products WHERE 1=1"
    params = []

    if search:
        query += " AND (name LIKE ? OR sku LIKE ? OR category LIKE ?)"
        like_term = f"%{search}%"
        params.extend([like_term, like_term, like_term])

    if low_stock_only:
        query += " AND current_stock <= reorder_level"

    query += " ORDER BY name ASC"
    products = conn.execute(query, params).fetchall()
    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "SKU",
        "Name",
        "Category",
        "Unit Cost",
        "Sell Price",
        "Current Stock",
        "Reorder Level",
        "Status",
        "Stock Value",
    ])

    for p in products:
        if p["current_stock"] == 0:
            status = "Out of Stock"
        elif p["current_stock"] <= p["reorder_level"]:
            status = "Reorder"
        else:
            status = "Ok"

        stock_value = round(p["current_stock"] * p["unit_cost"], 2)

        writer.writerow([
            p["sku"],
            p["name"],
            p["category"],
            p["unit_cost"],
            p["sell_price"],
            p["current_stock"],
            p["reorder_level"],
            status,
            stock_value
        ])

        filename = f"omni-stocker-products-{datetime.now().strftime("%Y%m%d")}.csv"

    return Response(
        "\ufeff" + output.getvalue(),
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
