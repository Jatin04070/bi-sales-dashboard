"""
seed_data.py — Generate and seed 2 years of realistic synthetic sales data.
Run once: python seed_data.py
"""

import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path

from database import init_db, executemany, DB_PATH

# ── Seed for reproducibility ───────────────────────────────────────────────
random.seed(42)

# ── Constants ──────────────────────────────────────────────────────────────
REGIONS   = ["North", "South", "East", "West"]
SEGMENTS  = ["Consumer", "Corporate", "SMB"]
STATUSES  = ["Completed", "Completed", "Completed", "Returned", "Pending"]

CATEGORIES = {
    "Electronics":      [(f"Laptop Pro {i}",   round(random.uniform(45000, 120000), 2)) for i in range(1, 6)]
                      + [(f"Smartphone {i}",    round(random.uniform(15000, 60000),  2)) for i in range(1, 6)]
                      + [(f"Wireless Earbuds {i}", round(random.uniform(2000, 8000), 2)) for i in range(1, 4)],
    "Furniture":        [(f"Office Chair {i}",  round(random.uniform(5000, 25000),   2)) for i in range(1, 5)]
                      + [(f"Standing Desk {i}", round(random.uniform(8000, 35000),   2)) for i in range(1, 5)],
    "Office Supplies":  [(f"Notebook Pack {i}", round(random.uniform(200, 800),      2)) for i in range(1, 6)]
                      + [(f"Pen Set {i}",       round(random.uniform(100, 500),      2)) for i in range(1, 6)]
                      + [(f"Planner {i}",       round(random.uniform(300, 1200),     2)) for i in range(1, 4)],
    "Clothing":         [(f"Business Suit {i}", round(random.uniform(3000, 12000),   2)) for i in range(1, 5)]
                      + [(f"Formal Shirt {i}",  round(random.uniform(800, 3000),     2)) for i in range(1, 5)],
    "Food & Beverage":  [(f"Premium Coffee {i}", round(random.uniform(500, 2500),    2)) for i in range(1, 5)]
                      + [(f"Snack Box {i}",     round(random.uniform(300, 1500),     2)) for i in range(1, 5)],
}

START_DATE = date(2024, 1, 1)
END_DATE   = date(2025, 12, 31)
NUM_CUSTOMERS = 500
NUM_ORDERS    = 5000


def random_date(start: date, end: date) -> date:
    """Return a random date between start and end with seasonal weighting."""
    delta = (end - start).days
    d = start + timedelta(days=random.randint(0, delta))
    # Boost orders in Q4 (Oct-Dec) by 40% — seasonal effect
    if d.month in (10, 11, 12) and random.random() < 0.4:
        d = start + timedelta(days=random.randint(274, delta))
    return d


def seed():
    print("[*] Initialising database...")
    init_db()

    with sqlite3.connect(DB_PATH) as conn:
        # Clear existing data
        conn.executescript("""
            DELETE FROM order_items;
            DELETE FROM orders;
            DELETE FROM products;
            DELETE FROM customers;
            UPDATE sqlite_sequence SET seq=0 WHERE name IN
                ('customers','products','orders','order_items');
        """)

    # ── Customers ──────────────────────────────────────────────────────────
    print(f"[*] Seeding {NUM_CUSTOMERS} customers...")
    first_names = ["Aarav","Aditi","Arjun","Divya","Ishaan","Kavya","Kiran",
                   "Meera","Neel","Priya","Rahul","Riya","Rohit","Sanya",
                   "Shiv","Sneha","Tanvi","Varun","Vikram","Zara",
                   "Amit","Bhavna","Chetan","Deepak","Esha","Farhan",
                   "Gaurav","Hina","Ishan","Jaya","Kunal","Lalita","Manav"]
    last_names  = ["Sharma","Verma","Patel","Gupta","Singh","Kumar","Mehta",
                   "Joshi","Rao","Kapoor","Malhotra","Nair","Reddy","Shah",
                   "Tiwari","Bose","Das","Chopra","Iyer","Pillai"]

    customers = []
    for _ in range(NUM_CUSTOMERS):
        name   = f"{random.choice(first_names)} {random.choice(last_names)}"
        email  = name.lower().replace(" ", ".") + f"{random.randint(1,999)}@email.com"
        region = random.choice(REGIONS)
        seg    = random.choice(SEGMENTS)
        signup = random_date(date(2023, 1, 1), START_DATE)
        customers.append((name, email, region, seg, signup.isoformat()))

    executemany(
        "INSERT INTO customers (name, email, region, segment, signup_date) VALUES (?,?,?,?,?)",
        customers
    )

    # ── Products ───────────────────────────────────────────────────────────
    print("[*] Seeding products...")
    products = []
    for category, items in CATEGORIES.items():
        for name, price in items:
            products.append((name, category, price))

    executemany(
        "INSERT INTO products (name, category, unit_price) VALUES (?,?,?)",
        products
    )

    # ── Orders & Order Items ────────────────────────────────────────────────
    print(f"[*] Seeding {NUM_ORDERS} orders...")
    from database import query_df
    cust_ids = query_df("SELECT customer_id, region FROM customers")
    prod_ids = query_df("SELECT product_id, unit_price FROM products")

    order_rows = []
    item_rows  = []

    for _ in range(NUM_ORDERS):
        cust = cust_ids.sample(1).iloc[0]
        order_date = random_date(START_DATE, END_DATE)
        status     = random.choices(STATUSES, weights=[60,60,60,10,10])[0]
        order_rows.append((
            int(cust["customer_id"]),
            order_date.isoformat(),
            cust["region"],
            status
        ))

    executemany(
        "INSERT INTO orders (customer_id, order_date, region, status) VALUES (?,?,?,?)",
        order_rows
    )

    order_ids = query_df("SELECT order_id FROM orders")["order_id"].tolist()

    for oid in order_ids:
        num_items = random.randint(1, 5)
        sampled   = prod_ids.sample(min(num_items, len(prod_ids)))
        for _, prod in sampled.iterrows():
            qty      = random.randint(1, 10)
            discount = random.choices([0.0, 0.05, 0.10, 0.15, 0.20],
                                      weights=[50, 20, 15, 10, 5])[0]
            item_rows.append((int(oid), int(prod["product_id"]), qty, discount))

    executemany(
        "INSERT INTO order_items (order_id, product_id, quantity, discount) VALUES (?,?,?,?)",
        item_rows
    )

    # ── Summary ─────────────────────────────────────────────────────────────
    from database import query_df as qdf
    n_orders = qdf("SELECT COUNT(*) AS n FROM orders").iloc[0]["n"]
    n_items  = qdf("SELECT COUNT(*) AS n FROM order_items").iloc[0]["n"]
    print(f"\n[OK] Done!  {NUM_CUSTOMERS} customers | {len(products)} products "
          f"| {n_orders} orders | {n_items} line items")
    print(f"     Database saved to: {DB_PATH}\n")


if __name__ == "__main__":
    seed()
