import sqlite3
import random
from datetime import date, timedelta

conn = sqlite3.connect("greenleaf.db")
cursor = conn.cursor()

# Admin user ID
cursor.execute(
    "SELECT user_id FROM users WHERE username = ?",
    ("admin",)
)
user = cursor.fetchone()

if user is None:
    print("Admin user not found!")
    conn.close()
    exit()

user_id = user[0]

# Get existing products
cursor.execute("SELECT product_id, unit_price FROM products")
products = cursor.fetchall()

if not products:
    print("No products found!")
    conn.close()
    exit()

# Avoid duplicate sales if script is run again
cursor.execute("SELECT COUNT(*) FROM sales")
existing_sales = cursor.fetchone()[0]

if existing_sales > 0:
    print("Sales already exist:", existing_sales)
    print("Skipping sample data generation.")
    conn.close()
    exit()

random.seed(42)

today = date.today()
start_date = today - timedelta(days=180)

for i in range(500):

    random_days = random.randint(0, 180)
    sale_date = start_date + timedelta(days=random_days)

    sale_time = (
        f"{random.randint(9, 21):02d}:"
        f"{random.randint(0, 59):02d}:00"
    )

    selected_products = random.sample(
        products,
        k=random.randint(1, 4)
    )

    sale_items = []
    total_amount = 0

    for product_id, price in selected_products:
        quantity = random.randint(1, 5)
        item_total = price * quantity

        sale_items.append(
            (product_id, quantity, price)
        )

        total_amount += item_total

    discount = random.choice([0, 0, 0, 10, 20, 30])

    cursor.execute("""
        INSERT INTO sales
        (sale_date, sale_time, user_id, total_amount, discount)
        VALUES (?, ?, ?, ?, ?)
    """, (
        sale_date.isoformat(),
        sale_time,
        user_id,
        total_amount,
        discount
    ))

    sale_id = cursor.lastrowid

    for product_id, quantity, price in sale_items:
        cursor.execute("""
            INSERT INTO sale_items
            (sale_id, product_id, quantity, price)
            VALUES (?, ?, ?, ?)
        """, (
            sale_id,
            product_id,
            quantity,
            price
        ))

conn.commit()

cursor.execute("SELECT COUNT(*) FROM sales")
print("Total sales records:", cursor.fetchone()[0])

cursor.execute("SELECT COUNT(*) FROM sale_items")
print("Total sale items:", cursor.fetchone()[0])

conn.close()