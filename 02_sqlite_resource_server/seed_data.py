import sqlite3
import os

DB_PATH = "ecommerce.db"

def seed():
    if os.path.exists(DB_PATH):
        os.remove(DB_PATH)

    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    cur.execute("""
    CREATE TABLE customers (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        email TEXT UNIQUE NOT NULL,
        tier TEXT CHECK(tier IN ('bronze', 'silver', 'gold', 'platinum')) DEFAULT 'bronze',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cur.execute("""
    CREATE TABLE products (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        sku TEXT UNIQUE NOT NULL,
        name TEXT NOT NULL,
        category TEXT NOT NULL,
        price REAL NOT NULL,
        stock_quantity INTEGER NOT NULL DEFAULT 0
    );
    """)

    cur.execute("""
    CREATE TABLE orders (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        customer_id INTEGER REFERENCES customers(id),
        order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
        total_amount REAL NOT NULL,
        status TEXT CHECK(status IN ('pending', 'processing', 'shipped', 'delivered', 'cancelled')) DEFAULT 'pending'
    );
    """)

    # Seed data
    customers = [
        ("Alice Johnson", "alice@example.com", "platinum"),
        ("Bob Smith", "bob@example.com", "gold"),
        ("Charlie Lee", "charlie@example.com", "silver"),
        ("Devika Nair", "devika@example.com", "platinum"),
        ("Ethan Hunt", "ethan@example.com", "bronze")
    ]
    cur.executemany("INSERT INTO customers (name, email, tier) VALUES (?, ?, ?);", customers)

    products = [
        ("SKU-AI-01", "Edge AI Accelerator NPU", "Hardware", 299.99, 45),
        ("SKU-AI-02", "Vector Database Appliance 1TB", "Hardware", 899.00, 12),
        ("SKU-SW-01", "MCP Enterprise Gateway License", "Software", 149.50, 500),
        ("SKU-SW-02", "Agent Orchestration Suite", "Software", 49.99, 250),
        ("SKU-BK-01", "LLM System Architecture Handbook", "Books", 39.95, 180)
    ]
    cur.executemany("INSERT INTO products (sku, name, category, price, stock_quantity) VALUES (?, ?, ?, ?, ?);", products)

    orders = [
        (1, 149.50, "delivered"),
        (1, 899.00, "shipped"),
        (2, 299.99, "processing"),
        (3, 39.95, "delivered"),
        (4, 1198.99, "delivered")
    ]
    cur.executemany("INSERT INTO orders (customer_id, total_amount, status) VALUES (?, ?, ?);", orders)

    conn.commit()
    conn.close()
    print(f"Database seeded successfully: {DB_PATH}")

if __name__ == "__main__":
    seed()
