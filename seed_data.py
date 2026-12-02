import sqlite3
import random
from datetime import date, timedelta

conn = sqlite3.connect("greenleaf.db")
cursor = conn.cursor()

products = [
    ("Apple", "Fruits", 120),
    ("Banana", "Fruits", 50),
    ("Orange", "Fruits", 80),
    ("Mango", "Fruits", 100),
    ("Grapes", "Fruits", 90),
    ("Watermelon", "Fruits", 40),
    ("Papaya", "Fruits", 60),
    ("Pineapple", "Fruits", 70),
    ("Guava", "Fruits", 55),
    ("Pomegranate", "Fruits", 150),

    ("Potato", "Vegetables", 30),
    ("Onion", "Vegetables", 40),
    ("Tomato", "Vegetables", 35),
    ("Carrot", "Vegetables", 45),
    ("Cabbage", "Vegetables", 30),
    ("Cauliflower", "Vegetables", 40),
    ("Spinach", "Vegetables", 25),
    ("Cucumber", "Vegetables", 35),
    ("Capsicum", "Vegetables", 60),
    ("Brinjal", "Vegetables", 40),

    ("Milk", "Dairy", 60),
    ("Butter", "Dairy", 120),
    ("Cheese", "Dairy", 180),
    ("Paneer", "Dairy", 100),
    ("Curd", "Dairy", 50),

    ("Rice", "Grains", 70),
    ("Wheat Flour", "Grains", 45),
    ("Oats", "Grains", 90),
    ("Poha", "Grains", 40),
    ("Dal", "Grains", 110),

    ("Sugar", "Grocery", 45),
    ("Salt", "Grocery", 20),
    ("Cooking Oil", "Grocery", 150),
    ("Tea", "Grocery", 120),
    ("Coffee", "Grocery", 180),

    ("Bread", "Bakery", 40),
    ("Biscuits", "Bakery", 30),
    ("Cake", "Bakery", 150),
    ("Bun", "Bakery", 25),
    ("Cookies", "Bakery", 80),

    ("Orange Juice", "Beverages", 90),
    ("Apple Juice", "Beverages", 100),
    ("Soft Drink", "Beverages", 50),
    ("Mineral Water", "Beverages", 20),
    ("Green Tea", "Beverages", 130),

    ("Soap", "Personal Care", 35),
    ("Shampoo", "Personal Care", 120),
    ("Toothpaste", "Personal Care", 65),
    ("Detergent", "Household", 100),
    ("Dishwash Liquid", "Household", 80)
]

random.seed(42)

today = date.today()

for name, category, price in products:

    expiry = today + timedelta(days=random.randint(20, 180))

    cursor.execute("""
        INSERT OR IGNORE INTO products
        (name, category, unit_price, stock_qty,
         reorder_level, expiry_date)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        name,
        category,
        price,
        random.randint(10, 100),
        random.randint(5, 15),
        expiry.isoformat()
    ))

conn.commit()

cursor.execute("SELECT COUNT(*) FROM products")
total = cursor.fetchone()[0]

print("Products in database:", total)

conn.close()