import sqlite3
import pytest


def get_connection(test_db):
    conn = sqlite3.connect(test_db)
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def create_test_sale(cursor):
    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, ?)
    """, ("testuser", "testhash", "admin"))

    user_id = cursor.lastrowid

    cursor.execute("""
        INSERT INTO sales
        (sale_date, sale_time, user_id, total_amount, discount)
        VALUES (?, ?, ?, ?, ?)
    """, ("2026-12-02", "10:00:00", user_id, 100, 0))

    return cursor.lastrowid


# TEST 1: Database tables created
def test_tables_created(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT name FROM sqlite_master
        WHERE type = 'table'
    """)

    tables = [row[0] for row in cursor.fetchall()]
    conn.close()

    assert "users" in tables
    assert "products" in tables
    assert "suppliers" in tables
    assert "sales" in tables
    assert "sale_items" in tables


# TEST 2: Product can be inserted
def test_add_product(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty, reorder_level)
        VALUES (?, ?, ?, ?, ?)
    """, ("Apple", "Fruits", 100, 20, 5))

    conn.commit()

    cursor.execute("SELECT name FROM products")
    product = cursor.fetchone()

    conn.close()

    assert product[0] == "Apple"


# TEST 3: Negative stock is not allowed
def test_product_stock_cannot_be_negative(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO products
            (name, category, unit_price, stock_qty, reorder_level)
            VALUES (?, ?, ?, ?, ?)
        """, ("Test Product", "Test", 50, -5, 5))

    conn.close()


# TEST 4: Duplicate username is not allowed
def test_duplicate_username_not_allowed(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, ?)
    """, ("daniyal", "hash123", "admin"))

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        """, ("daniyal", "hash456", "cashier"))

    conn.close()


# TEST 5: Invalid user role is not allowed
def test_invalid_user_role_not_allowed(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO users (username, password_hash, role)
            VALUES (?, ?, ?)
        """, ("testuser", "hash123", "manager"))

    conn.close()


# TEST 6: Negative product price is not allowed
def test_product_price_cannot_be_negative(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO products
            (name, category, unit_price, stock_qty, reorder_level)
            VALUES (?, ?, ?, ?, ?)
        """, ("Test Product", "Test", -10, 10, 5))

    conn.close()


# TEST 7: Negative sale amount is not allowed
def test_sale_amount_cannot_be_negative(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, ?)
    """, ("cashier", "hash123", "cashier"))

    user_id = cursor.lastrowid

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO sales
            (sale_date, sale_time, user_id, total_amount, discount)
            VALUES (?, ?, ?, ?, ?)
        """, ("2026-12-02", "10:00:00", user_id, -100, 0))

    conn.close()


# TEST 8: Sale quantity must be greater than zero
def test_sale_quantity_must_be_positive(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    sale_id = create_test_sale(cursor)

    cursor.execute("""
        INSERT INTO products
        (name, category, unit_price, stock_qty, reorder_level)
        VALUES (?, ?, ?, ?, ?)
    """, ("Apple", "Fruits", 100, 20, 5))

    product_id = cursor.lastrowid

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO sale_items
            (sale_id, product_id, quantity, price)
            VALUES (?, ?, ?, ?)
        """, (sale_id, product_id, 0, 100))

    conn.close()


# TEST 9: Invalid supplier ID is rejected
def test_invalid_supplier_id_rejected(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO products
            (name, category, unit_price, stock_qty,
             reorder_level, supplier_id)
            VALUES (?, ?, ?, ?, ?, ?)
        """, ("Apple", "Fruits", 100, 20, 5, 999))

    conn.close()


# TEST 10: Invalid product ID in sale item is rejected
def test_invalid_product_id_in_sale_item_rejected(test_db):
    conn = get_connection(test_db)
    cursor = conn.cursor()

    sale_id = create_test_sale(cursor)

    with pytest.raises(sqlite3.IntegrityError):
        cursor.execute("""
            INSERT INTO sale_items
            (sale_id, product_id, quantity, price)
            VALUES (?, ?, ?, ?)
        """, (sale_id, 999, 1, 100))

    conn.close()