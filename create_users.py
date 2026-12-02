from database import create_connection
from werkzeug.security import generate_password_hash

def create_user(username, password, role):

    conn = create_connection()
    cursor = conn.cursor()

    password_hash = generate_password_hash(password)

    try:
        cursor.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, ?)
        """, (username, password_hash, role))

        conn.commit()
        print(f"{role.capitalize()} account created successfully!")

    except Exception as e:
        print("Error:", e)

    finally:
        conn.close()


# Create Admin
create_user("admin", "Admin@123", "admin")

# Create Cashier
create_user("cashier", "Cashier@123", "cashier")