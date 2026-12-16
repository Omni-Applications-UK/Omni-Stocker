# Created at 20:48 on 16/12/2026
# Created by William Nutter, Jamie Smith
# 
# Database.py Usecase:
# Database.py is intended for requesting database, initialising database,
# as well as execution of commands.

import sqlite3

DB_NAME = "stock.db" # This can be changed, however be careful if migrating.

# get_db() is resposible for
# connecting to the database as well
# as ensuring foreign keys are set to ON
def get_db():
    conn = sqlite3.connect(DB_NAME)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

# init_db() is responsible for
# making use of conn and cursor
# as to be able to get to the database 
# and execute different commands. Including
# creating the products and stock_movements table
def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            sku TEXT UNIQUE NOT NULL,
            name TEXT NOT NULL,
            category TEXT DEFAULT 'General',
            unit_cost REAL DEFAULT 0.0,
            sell_price REAL DEFAULT 0.0,
            reorder_level INTEGER DEFAULT 5,
            current_stock INTEGER DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS stock_movements (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            change_amount INTEGER NOT NULL,
            movement_type TEXT NOT NULL CHECK(movement_type IN ('IN', 'OUT', 'ADJUST')),
            reference TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(id) ON DELETE CASCADE
        );
    """)

    conn.commit()
    conn.close()

if __name__ == "__main__":
    init_db()
    print("Database Initalised and Created Successfully.")