erDiagram
    USERS ||--o{ SALES : creates
    SUPPLIERS ||--o{ PRODUCTS : supplies
    SALES ||--|{ SALE_ITEMS : contains
    PRODUCTS ||--o{ SALE_ITEMS : included_in

    USERS {
        int user_id PK
        string username
        string password_hash
        string role
    }

    SUPPLIERS {
        int supplier_id PK
        string name
        string phone
        string email
    }

    PRODUCTS {
        int product_id PK
        string name
        string category
        float unit_price
        int stock_qty
        int reorder_level
        string expiry_date
        int supplier_id FK
    }

    SALES {
        int sale_id PK
        string sale_date
        string sale_time
        int user_id FK
        float total_amount
        float discount
    }

    SALE_ITEMS {
        int sale_item_id PK
        int sale_id FK
        int product_id FK
        int quantity
        float price
    }