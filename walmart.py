import csv
import sqlite3
from collections import Counter, defaultdict

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "shipment_database.db"
DATA_DIR = BASE_DIR / "data"


def read_csv(name):
    with open(DATA_DIR / name, newline="") as f:
        return list(csv.DictReader(f))


def get_product_id(cursor, name, cache):
    """Return the id for a product name, inserting it the first time it's seen."""
    if name not in cache:
        cursor.execute("INSERT OR IGNORE INTO product (name) VALUES (?)", (name,))
        cursor.execute("SELECT id FROM product WHERE name = ?", (name,))
        cache[name] = cursor.fetchone()[0]
    return cache[name]


def main():
    connection = sqlite3.connect(DB_PATH)
    cursor = connection.cursor()
    product_ids = {}

    # --- Spreadsheet 0: self-contained, one row = one product line in a shipment ---
    for row in read_csv("shipping_data_0.csv"):
        product_id = get_product_id(cursor, row["product"], product_ids)
        cursor.execute(
            "INSERT INTO shipment (product_id, quantity, origin, destination) "
            "VALUES (?, ?, ?, ?)",
            (product_id, int(row["product_quantity"]),
             row["origin_warehouse"], row["destination_store"]),
        )

    # --- Spreadsheets 1 & 2: one row per unit; origin/destination live in sheet 2 ---
    locations = {
        row["shipment_identifier"]: (row["origin_warehouse"], row["destination_store"])
        for row in read_csv("shipping_data_2.csv")
    }

    # shipment_identifier -> Counter({product: quantity})
    shipments = defaultdict(Counter)
    for row in read_csv("shipping_data_1.csv"):
        shipments[row["shipment_identifier"]][row["product"]] += 1

    for shipment_id, products in shipments.items():
        origin, destination = locations[shipment_id]
        for product, quantity in products.items():
            product_id = get_product_id(cursor, product, product_ids)
            cursor.execute(
                "INSERT INTO shipment (product_id, quantity, origin, destination) "
                "VALUES (?, ?, ?, ?)",
                (product_id, quantity, origin, destination),
            )

    connection.commit()
    connection.close()


if __name__ == "__main__":
    main()