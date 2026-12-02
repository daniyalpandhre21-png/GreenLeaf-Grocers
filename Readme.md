GreenLeaf Grocers

Inventory & Sales Management System with Analytics Dashboard

Project Overview

GreenLeaf Grocers is a Python-based web application developed to manage retail store inventory, products, suppliers, billing, and sales analytics.

The system helps small and medium-sized grocery stores manage their daily operations efficiently.

Features

* User Login and Role-Based Access (Admin and Cashier)
* Product Management (Add, Edit, Delete, Search)
* Inventory and Stock Management
* Low Stock Alerts
* Near Expiry Product Alerts
* Supplier Management
* Multi-Product Billing System
* Automatic Stock Deduction After Sales
* Discount Management
* Sales History and Bill Details
* Print Bill Functionality
* CSV Product Import and Export
* Daily and Monthly Sales Reports
* Top-Selling Products Analysis
* Category-Wise Sales Analysis
* Slow-Moving Products Analysis
* Interactive Analytics Dashboard
* Revenue and Quantity Charts
* Dashboard KPIs

Technologies Used

* Python
* Flask
* SQLite
* Pandas
* HTML
* CSS
* JavaScript
* Chart.js
* Pytest

Project Structure

GreenLeaf_Grocers/
│
├── app.py
├── database.py
├── greenleaf.db
├── check_db.py
├── create_users.py
├── seed_data.py
├── seed_sales.py
├── requirements.txt
├── ER_Diagram.md
├── README.md
│
├── templates/
│
├── static/
│
└── tests/
    ├── conftest.py
    ├── test_database.py
    └── test_routes.py

Installation and Setup

1. Clone or download the project.
2. Open the project folder in VS Code.
3. Create and activate a Python virtual environment.
4. Install the required packages:

pip install -r requirements.txt

5. Run the application:

python app.py

6. Open your browser and visit:

http://127.0.0.1:5000

Running Unit Tests

Run the following command in the project terminal:

pytest

The project currently has 18 passing unit tests covering database operations and Flask routes.

Database

SQLite is used to store:

* Users
* Products
* Suppliers
* Sales
* Sale Items

User Roles

Admin

* Manage products and suppliers
* View inventory
* Access sales reports and analytics

Cashier

* Access billing functionality
* View permitted sales information

Project Objective

The main objective is to provide a simple and efficient inventory and sales management solution that reduces manual work, improves stock tracking, and provides useful sales insights.

Developer

Python Developer Project

Project Name: GreenLeaf Grocers
Project Type: Inventory & Sales Management System with Analytics Dashboard