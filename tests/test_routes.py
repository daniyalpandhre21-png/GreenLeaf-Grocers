import sqlite3
from werkzeug.security import generate_password_hash


# TEST 1: Login page opens
def test_login_page(client):
    response = client.get("/login")

    assert response.status_code == 200


# TEST 2: Dashboard redirects without login
def test_dashboard_requires_login(client):
    response = client.get("/")

    assert response.status_code == 302
    assert "/login" in response.location


# TEST 3: Invalid login is rejected
def test_invalid_login(client):
    response = client.post("/login", data={
        "username": "wronguser",
        "password": "wrongpassword"
    })

    assert response.status_code == 200
    assert b"Invalid username or password" in response.data


# TEST 4: Valid login opens dashboard
def test_valid_login(client, test_db):
    conn = sqlite3.connect(test_db)

    password_hash = generate_password_hash("Test@123")

    conn.execute("""
        INSERT INTO users (username, password_hash, role)
        VALUES (?, ?, ?)
    """, ("testadmin", password_hash, "admin"))

    conn.commit()
    conn.close()

    response = client.post("/login", data={
        "username": "testadmin",
        "password": "Test@123"
    }, follow_redirects=True)

    assert response.status_code == 200

# TEST 5: Logout works
def test_logout(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/logout")

    assert response.status_code == 302
    assert "/login" in response.location

    with client.session_transaction() as session:
        assert "user_id" not in session


# TEST 6: Logged-in user can access dashboard
def test_logged_in_dashboard(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/")

    assert response.status_code == 200


# TEST 7: Cashier cannot access products page
def test_cashier_cannot_access_products(client):
    with client.session_transaction() as session:
        session["user_id"] = 2
        session["username"] = "testcashier"
        session["role"] = "cashier"

    response = client.get("/products")

    assert response.status_code == 403


# TEST 8: Admin can access products page
def test_admin_can_access_products(client):
    with client.session_transaction() as session:
        session["user_id"] = 1
        session["username"] = "testadmin"
        session["role"] = "admin"

    response = client.get("/products")

    assert response.status_code == 200