from flask import Flask, render_template, request, redirect, session, abort
from werkzeug.security import check_password_hash
from database import create_connection as original_create_connection
from datetime import date
from datetime import datetime
import csv
import io
import pandas as pd
from flask import Response
def create_connection():
    import os
    import sqlite3

    test_db = os.environ.get("TEST_DATABASE")

    if test_db:
        conn = sqlite3.connect(test_db)
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    return original_create_connection()
app = Flask(__name__)

app.secret_key = "greenleaf-development-secret-key"


# =====================================
# 1. LOGIN PAGE
# =====================================

@app.route('/login', methods=['GET', 'POST'])
def login():

    error = None

    if request.method == 'POST':

        username = request.form['username']
        password = request.form['password']

        conn = create_connection()
        cursor = conn.cursor()

        cursor.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        )

        user = cursor.fetchone()
        conn.close()

        if user and check_password_hash(user[2], password):

            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[3]

            return redirect('/')

        else:
            error = "Invalid username or password!"

    return render_template('login.html', error=error)


# =====================================
# 2. DASHBOARD PAGE
# =====================================

@app.route('/')
def home():

    if 'user_id' not in session:
        return redirect('/login')

    conn = create_connection()

    total_products = conn.execute(
        "SELECT COUNT(*) FROM products"
    ).fetchone()[0]

    total_sales = conn.execute(
        "SELECT COUNT(*) FROM sales"
    ).fetchone()[0]

    total_revenue = conn.execute(
        "SELECT COALESCE(SUM(total_amount), 0) FROM sales"
    ).fetchone()[0]

    low_stock_count = conn.execute(
        "SELECT COUNT(*) FROM products WHERE stock_qty <= reorder_level"
    ).fetchone()[0]
    average_bill_value = (
        total_revenue / total_sales if total_sales > 0 else 0
    )
    total_quantity_sold = conn.execute("""
    SELECT COALESCE(SUM(quantity), 0)
    FROM sale_items
""").fetchone()[0]
    current_stock = conn.execute("""
    SELECT COALESCE(SUM(stock_qty), 0)
    FROM products
""").fetchone()[0]
    stock_turnover = (
    total_quantity_sold / current_stock
    if current_stock > 0 else 0
)
                       
    recent_sales = conn.execute("""
    SELECT sale_id, sale_date, total_amount
    FROM sales
    ORDER BY sale_id DESC
    LIMIT 5
""").fetchall()
    daily_chart = conn.execute("""
    SELECT sale_date, SUM(total_amount)
    FROM sales
    GROUP BY sale_date
    ORDER BY sale_date
""").fetchall()
    daily_labels = [row[0] for row in daily_chart]
    daily_values = [row[1] for row in daily_chart]
    category_chart = conn.execute("""
    SELECT p.category, SUM(si.quantity * si.price)
    FROM sale_items si
    JOIN products p ON si.product_id = p.product_id
    GROUP BY p.category
    ORDER BY SUM(si.quantity * si.price) DESC
""").fetchall()
    category_labels = [row[0] for row in category_chart]
    category_values = [row[1] for row in category_chart]
    top_category_share = (
        max(category_values) / total_revenue * 100
        if category_values and total_revenue > 0 else 0
    )
    quantity_chart = conn.execute("""
    SELECT sales.sale_date,
           SUM(sale_items.quantity)
    FROM sales
    JOIN sale_items
    ON sales.sale_id = sale_items.sale_id
    GROUP BY sales.sale_date
    ORDER BY sales.sale_date
""").fetchall()
    quantity_labels = [row[0] for row in quantity_chart]
    quantity_values = [row[1] for row in quantity_chart]
    conn.close()    

    return render_template(
        'index.html',
        total_products=total_products,
        total_sales=total_sales,
        total_revenue=total_revenue,
        low_stock_count=low_stock_count,
        recent_sales=recent_sales,
        daily_labels=daily_labels,
        daily_values=daily_values,
        category_labels=category_labels,
        category_values=category_values,
        average_bill_value=average_bill_value,
        stock_turnover=stock_turnover,
        top_category_share=top_category_share,
        quantity_labels=quantity_labels,
        quantity_values=quantity_values
    )
@app.route('/low-stock')
def low_stock():
    if 'user_id' not in session:
        return redirect('/login')

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT product_id, name, category, stock_qty, reorder_level
        FROM products
        WHERE stock_qty <= reorder_level
        ORDER BY stock_qty ASC
    """)

    products = cursor.fetchall()
    conn.close()

    return render_template(
        'low_stock.html',
        products=products
    )

@app.route('/expiry-alerts')
def expiry_alerts():
    if 'user_id' not in session:
        return redirect('/login')

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT product_id, name, category, expiry_date, stock_qty
        FROM products
        WHERE expiry_date IS NOT NULL
        AND expiry_date != ''
        AND date(expiry_date) <= date('now', '+15 days')
        ORDER BY date(expiry_date) ASC
    """)

    products = cursor.fetchall()
    conn.close()

    return render_template(
        'expiry_alerts.html',
        products=products
    )

@app.route('/billing', methods=['GET', 'POST'])
def billing():
    if 'user_id' not in session:
        return redirect('/login')

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT product_id, name, unit_price, stock_qty
        FROM products
        ORDER BY name
    """)
    products = cursor.fetchall()

    if request.method == 'POST':
        try:
            product_ids = request.form.getlist('product_id[]')
            quantities = request.form.getlist('quantity[]')

            if not product_ids:
                raise ValueError("Please select at least one product.")

            discount_percentage = float(
                request.form.get('discount_percentage', 0)
            )

            if not 0 <= discount_percentage <= 100:
                raise ValueError("Discount must be between 0 and 100%.")

            items = []
            total_amount = 0
            product_quantities = {}

            for product_id, quantity in zip(product_ids, quantities):
                if not product_id or not quantity:
                    raise ValueError("Please select product and quantity.")

                product_id = int(product_id)
                quantity = int(quantity)

                if quantity <= 0:
                    raise ValueError("Quantity must be greater than zero.")

                cursor.execute("""
                    SELECT name, unit_price, stock_qty
                    FROM products
                    WHERE product_id = ?
                """, (product_id,))

                product = cursor.fetchone()

                if product is None:
                    raise ValueError("Product not found.")

                name, price, stock = product

                product_quantities[product_id] = (
                    product_quantities.get(product_id, 0) + quantity
                )

                items.append((product_id, name, price, quantity))
                total_amount += price * quantity

            # Check combined quantities for duplicate products
            for product_id, total_quantity in product_quantities.items():
                cursor.execute("""
                    SELECT name, stock_qty
                    FROM products
                    WHERE product_id = ?
                """, (product_id,))

                name, stock = cursor.fetchone()

                if total_quantity > stock:
                    raise ValueError(f"Not enough stock for {name}.")

            discount = round(
                total_amount * discount_percentage / 100, 2
            )

            final_amount = round(total_amount - discount, 2)

            now = datetime.now()

            cursor.execute("""
                INSERT INTO sales
                (sale_date, sale_time, user_id, total_amount, discount)
                VALUES (?, ?, ?, ?, ?)
            """, (
                now.date().isoformat(),
                now.strftime('%H:%M:%S'),
                session['user_id'],
                final_amount,
                discount
            ))

            sale_id = cursor.lastrowid

            for product_id, name, price, quantity in items:
                cursor.execute("""
                    INSERT INTO sale_items
                    (sale_id, product_id, quantity, price)
                    VALUES (?, ?, ?, ?)
                """, (sale_id, product_id, quantity, price))

                cursor.execute("""
                    UPDATE products
                    SET stock_qty = stock_qty - ?
                    WHERE product_id = ?
                """, (quantity, product_id))

            conn.commit()
            conn.close()

            return (
                f"Bill created successfully! Sale ID: {sale_id}. "
                f"Subtotal: ₹{total_amount:.2f}. "
                f"Discount: ₹{discount:.2f}. "
                f"Final Total: ₹{final_amount:.2f}"
            )

        except (ValueError, TypeError) as error:
            conn.rollback()
            conn.close()
            return str(error), 400

        except Exception:
            conn.rollback()
            conn.close()
            return "Something went wrong while creating the bill.", 500

    conn.close()
    return render_template('billing.html', products=products)

@app.route('/sales-history')
def sales_history():
    if 'user_id' not in session:
        return redirect('/login')

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            sales.sale_id,
            sales.sale_date,
            sales.sale_time,
            users.username,
            sales.total_amount,
            sales.discount
        FROM sales
        JOIN users
        ON sales.user_id = users.user_id
        ORDER BY sales.sale_id DESC
    """)

    sales = cursor.fetchall()
    conn.close()

    return render_template(
        'sales_history.html',
        sales=sales
    )

@app.route('/sale-details/<int:sale_id>')
def sale_details(sale_id):
    if 'user_id' not in session:
        return redirect('/login')

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT
            sales.sale_id,
            sales.sale_date,
            sales.sale_time,
            users.username,
            sales.total_amount,
            sales.discount
        FROM sales
        JOIN users
        ON sales.user_id = users.user_id
        WHERE sales.sale_id = ?
    """, (sale_id,))

    sale = cursor.fetchone()

    if sale is None:
        conn.close()
        return "Sale not found!", 404

    cursor.execute("""
        SELECT
            products.name,
            sale_items.quantity,
            sale_items.price,
            sale_items.quantity * sale_items.price
        FROM sale_items
        JOIN products
        ON sale_items.product_id = products.product_id
        WHERE sale_items.sale_id = ?
    """, (sale_id,))

    items = cursor.fetchall()

    conn.close()

    return render_template(
        'sale_details.html',
        sale=sale,
        items=items
    )

@app.route('/suppliers')
def suppliers():
    if 'user_id' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        return "Access denied! Admin only.", 403

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT supplier_id, name, phone, email
        FROM suppliers
        ORDER BY supplier_id DESC
    """)

    supplier_list = cursor.fetchall()
    conn.close()

    return render_template(
        'suppliers.html',
        suppliers=supplier_list
    )

@app.route('/add-supplier', methods=['POST'])
def add_supplier():
    if 'user_id' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        return "Access denied! Admin only.", 403

    name = request.form.get('name', '').strip()
    phone = request.form.get('phone', '').strip()
    email = request.form.get('email', '').strip()

    if not name:
        return "Supplier name is required.", 400

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO suppliers (name, phone, email)
        VALUES (?, ?, ?)
    """, (name, phone, email))

    conn.commit()
    conn.close()

    return redirect('/suppliers')

@app.route('/edit-supplier/<int:supplier_id>', methods=['GET', 'POST'])
def edit_supplier(supplier_id):
    if 'user_id' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        return "Access denied! Admin only.", 403

    conn = create_connection()
    cursor = conn.cursor()

    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()

        if not name:
            conn.close()
            return "Supplier name is required.", 400

        cursor.execute("""
            UPDATE suppliers
            SET name = ?, phone = ?, email = ?
            WHERE supplier_id = ?
        """, (name, phone, email, supplier_id))

        conn.commit()
        conn.close()

        return redirect('/suppliers')

    cursor.execute("""
        SELECT supplier_id, name, phone, email
        FROM suppliers
        WHERE supplier_id = ?
    """, (supplier_id,))

    supplier = cursor.fetchone()
    conn.close()

    if supplier is None:
        return "Supplier not found!", 404

    return render_template('edit_supplier.html', supplier=supplier)

@app.route('/delete-supplier/<int:supplier_id>', methods=['POST'])
def delete_supplier(supplier_id):
    if 'user_id' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        return "Access denied! Admin only.", 403

    conn = create_connection()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            DELETE FROM suppliers
            WHERE supplier_id = ?
        """, (supplier_id,))

        conn.commit()
        conn.close()

        return redirect('/suppliers')

    except Exception:
        conn.rollback()
        conn.close()
        return "Supplier cannot be deleted because products are linked to it.", 400


# =====================================
# 3. PRODUCT MANAGEMENT
# =====================================

@app.route('/products', methods=['GET', 'POST'])
def products():

    if 'user_id' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        abort(403)

    conn = create_connection()
    cursor = conn.cursor()

    # ADD NEW PRODUCT

    if request.method == 'POST':

        try:
            name = request.form['name'].strip()
            category = request.form['category'].strip()

            price = float(request.form['price'])
            stock = int(request.form['stock'])
            reorder_level = int(request.form['reorder_level'])

            expiry_date = request.form.get('expiry_date') or None

            if not name or not category:
                raise ValueError("Name and category are required.")

            if price < 0 or stock < 0 or reorder_level < 0:
                raise ValueError("Values cannot be negative.")

            if expiry_date:
                date.fromisoformat(expiry_date)

            cursor.execute("""
                INSERT INTO products
                (name, category, unit_price, stock_qty,
                 reorder_level, expiry_date)

                VALUES (?, ?, ?, ?, ?, ?)
            """, (
                name,
                category,
                price,
                stock,
                reorder_level,
                expiry_date
            ))

            conn.commit()
            conn.close()

            return redirect('/products')

        except (ValueError, TypeError):
            conn.close()
            return "Invalid product details. Please check your inputs.", 400

    # SEARCH PRODUCT

    search = request.args.get('search', '').strip()

    if search:

        cursor.execute("""
            SELECT product_id, name, category, unit_price,
                   stock_qty, reorder_level, expiry_date

            FROM products

            WHERE name LIKE ? OR category LIKE ?

            ORDER BY product_id DESC

        """, (f'%{search}%', f'%{search}%'))

    else:

        cursor.execute("""
            SELECT product_id, name, category, unit_price,
                   stock_qty, reorder_level, expiry_date

            FROM products

            ORDER BY product_id DESC
        """)

    products = cursor.fetchall()

    conn.close()

    return render_template(
        'products.html',
        products=products
    )

# =====================================
# EDIT PRODUCT
# =====================================

@app.route('/edit_product/<int:product_id>',
           methods=['GET', 'POST'])
def edit_product(product_id):

    if 'user_id' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        abort(403)

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT * FROM products WHERE product_id = ?",
        (product_id,)
    )

    product = cursor.fetchone()

    if product is None:
        conn.close()
        abort(404)

    if request.method == 'POST':

        try:
            name = request.form['name'].strip()
            category = request.form['category'].strip()
            price = float(request.form['price'])
            stock = int(request.form['stock'])
            reorder_level = int(request.form['reorder_level'])
            expiry_date = request.form.get('expiry_date') or None

            if not name or not category:
                raise ValueError()

            if price < 0 or stock < 0 or reorder_level < 0:
                raise ValueError()

            if expiry_date:
                date.fromisoformat(expiry_date)

            cursor.execute("""
                UPDATE products
                SET name = ?,
                    category = ?,
                    unit_price = ?,
                    stock_qty = ?,
                    reorder_level = ?,
                    expiry_date = ?
                WHERE product_id = ?
            """, (
                name, category, price, stock,
                reorder_level, expiry_date, product_id
            ))

            conn.commit()
            conn.close()

            return redirect('/products')

        except (ValueError, TypeError):
            conn.close()
            return "Invalid product details!", 400

    conn.close()

    return render_template(
        'edit_product.html',
        product=product
    )
# =====================================
# DELETE PRODUCT
# =====================================

@app.route('/delete_product/<int:product_id>', methods=['POST'])
def delete_product(product_id):

    if 'user_id' not in session:
        return redirect('/login')

    if session.get('role') != 'admin':
        abort(403)

    conn = create_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT product_id FROM products WHERE product_id = ?",
        (product_id,)
    )

    product = cursor.fetchone()

    if product is None:
        conn.close()
        abort(404)

    try:
        cursor.execute(
            "DELETE FROM products WHERE product_id = ?",
            (product_id,)
        )

        conn.commit()

    except Exception:
        conn.close()
        return "Product cannot be deleted because it is used in sales.", 400

    conn.close()

    return redirect('/products')


# =====================================
# 4. LOGOUT
# =====================================

@app.route('/logout')
def logout():

    session.clear()

    return redirect('/login')


# =====================================
# 5. RUN APPLICATION
# =====================================
@app.route("/export-products")
def export_products():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access Denied"

    conn = create_connection()

    products = conn.execute("""
        SELECT name, category, unit_price, stock_qty,
               reorder_level, expiry_date, supplier_id
        FROM products
    """).fetchall()

    conn.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "name", "category", "unit_price", "stock_qty",
        "reorder_level", "expiry_date", "supplier_id"
    ])

    writer.writerows(products)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition": "attachment; filename=products.csv"
        }
    )

@app.route("/import-products", methods=["GET", "POST"])
def import_products():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return "Access Denied"

    if request.method == "POST":
        file = request.files.get("file")

        if not file or file.filename == "":
            return "Please select a CSV file"

        try:
            stream = io.StringIO(file.stream.read().decode("utf-8-sig"))
            reader = csv.DictReader(stream)

            required_columns = [
                "name", "category", "unit_price", "stock_qty",
                "reorder_level", "expiry_date", "supplier_id"
            ]

            if not reader.fieldnames or not all(
                column in reader.fieldnames for column in required_columns
            ):
                return "CSV columns are incorrect. Export a CSV first."

            conn = create_connection()
            count = 0

            try:
                for row in reader:
                    name = row["name"].strip()
                    category = row["category"].strip()

                    if not name or not category:
                        continue

                    unit_price = float(row["unit_price"])
                    stock_qty = int(row["stock_qty"])
                    reorder_level = int(row["reorder_level"])

                    if unit_price < 0 or stock_qty < 0 or reorder_level < 0:
                        continue

                    expiry_date = row["expiry_date"].strip() or None
                    supplier_id = row["supplier_id"].strip() or None

                    conn.execute("""
                        INSERT INTO products
                        (name, category, unit_price, stock_qty,
                         reorder_level, expiry_date, supplier_id)
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                    """, (
                        name, category, unit_price, stock_qty,
                        reorder_level, expiry_date, supplier_id
                    ))

                    count += 1

                conn.commit()

            except Exception:
                conn.rollback()
                raise

            finally:
                conn.close()

            return f"Successfully imported {count} products!"

        except Exception as e:
            return f"Import failed: {e}"

    return render_template("import_products.html")
@app.route("/daily-revenue")
def daily_revenue():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role")  != "admin":
        abort(403)

    conn = create_connection()

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    query = "SELECT sale_date, total_amount FROM sales WHERE 1=1"
    params = []
    if start_date:
        query += " AND sale_date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND sale_date <= ?"
        params.append(end_date)
        
    df = pd.read_sql_query(
        query,
        conn,
        params=params
)

    conn.close()

    if df.empty:
        daily_data = []
    else:
        df["sale_date"] = pd.to_datetime(df["sale_date"])

        daily_sales = df.groupby(
            df["sale_date"].dt.date
        )["total_amount"].sum().reset_index()

        daily_data = daily_sales.values.tolist()

    return render_template(
        "daily_revenue.html",
        daily_data=daily_data,
        start_date=start_date,
        end_date=end_date
    )
@app.route("/monthly-revenue")
def monthly_revenue():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role")  != "admin":
        abort(403)

    conn = create_connection()

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")
    query = "SELECT sale_date, total_amount FROM sales WHERE 1=1"
    params = []
    if start_date:
            query += " AND sale_date >= ?"
            params.append(start_date)
    
    if end_date:
            query += " AND sale_date <= ?"
            params.append(end_date)
            
    df = pd.read_sql_query(
            query,
            conn,
            params=params
    )

  

    conn.close()

    if df.empty:
        monthly_data = []
    else:
        df["sale_date"] = pd.to_datetime(df["sale_date"])

        df["month"] = df["sale_date"].dt.to_period("M").astype(str)

        monthly_sales = df.groupby("month")["total_amount"].sum().reset_index()

        monthly_data = monthly_sales.values.tolist()

    return render_template(
        "monthly_revenue.html",
        monthly_data=monthly_data,
        start_date=start_date,
        end_date=end_date
    )
@app.route("/top-products")
def top_products():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role")  != "admin":
        abort(403)

    conn = create_connection()

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    query = """
        SELECT products.name,
               SUM(sale_items.quantity) AS total_sold
        FROM sale_items
        JOIN products
        ON sale_items.product_id = products.product_id
        JOIN sales
        ON sale_items.sale_id = sales.sale_id
        WHERE 1=1
    """

    params = []

    if start_date:
        query += " AND sales.sale_date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND sales.sale_date <= ?"
        params.append(end_date)

    query += """
        GROUP BY products.product_id, products.name
        ORDER BY total_sold DESC
        LIMIT 10
    """

    df = pd.read_sql_query(
        query,
        conn,
        params=params
    )

    conn.close()

    top_data = df.values.tolist()

    return render_template(
        "top_products.html",
        top_data=top_data,
        start_date=start_date,
        end_date=end_date
    )
@app.route("/category-sales")
def category_sales():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role")  != "admin":
        abort(403)

    conn = create_connection()

    start_date = request.args.get("start_date")
    end_date = request.args.get("end_date")

    query = """
        SELECT products.category,
               SUM(sale_items.quantity * sale_items.price) AS total_sales
        FROM sale_items
        JOIN products
        ON sale_items.product_id = products.product_id
        JOIN sales
        ON sale_items.sale_id = sales.sale_id
        WHERE 1=1
    """

    params = []

    if start_date:
        query += " AND sales.sale_date >= ?"
        params.append(start_date)

    if end_date:
        query += " AND sales.sale_date <= ?"
        params.append(end_date)

    query += """
        GROUP BY products.category
        ORDER BY total_sales DESC
    """

    df = pd.read_sql_query(
        query,
        conn,
        params=params
    )

    conn.close()

    category_data = df.values.tolist()

    return render_template(
        "category_sales.html",
        category_data=category_data,
        start_date=start_date,
        end_date=end_date
    )
@app.route("/slow-moving")
def slow_moving():
    if "user_id" not in session:
        return redirect("/login")
    if session.get("role")  != "admin":
        abort(403)

    conn = create_connection()

    df = pd.read_sql_query("""
        SELECT
            products.name,
            products.stock_qty,
            COALESCE(SUM(sale_items.quantity), 0) AS total_sold
        FROM products
        LEFT JOIN sale_items
        ON products.product_id = sale_items.product_id
        AND sale_items.sale_id IN (
            SELECT sale_id
            FROM sales
            WHERE sale_date >= date('now', '-30 days')
        )
        GROUP BY products.product_id,
                 products.name,
                 products.stock_qty
        ORDER BY total_sold ASC
        LIMIT 10
    """, conn)

    conn.close()

    slow_data = df.values.tolist()

    return render_template(
        "slow_moving.html",
        slow_data=slow_data
    )
@app.route("/inventory")
def inventory():

    if "user_id" not in session:
        return redirect("/login")
    if session.get("role")  != "admin":
        abort(403)

    conn = create_connection()

    inventory_data = conn.execute("""
        SELECT
            product_id,
            name,
            category,
            stock_qty,
            reorder_level,
            expiry_date
        FROM products
        ORDER BY name
    """).fetchall()

    conn.close()

    return render_template(
        "inventory.html",
        inventory_data=inventory_data
    )
@app.route("/reports")
def reports():

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role")  != "admin":
        abort(403)
    return render_template("reports.html")
if __name__ == '__main__':

    app.run(debug=True)