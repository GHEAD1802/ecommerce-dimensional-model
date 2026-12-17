# Generic e-commerce dimensional model with sales and inventory marts.
# Deterministic synthetic retail data; no real store, customer, or order data.

from __future__ import annotations

import argparse
import csv
import json
import random
import sqlite3
from datetime import date, timedelta
from pathlib import Path


PRODUCTS = [
    ("P001", "Trail Shoes", "Footwear", 129.99),
    ("P002", "Insulated Jacket", "Outerwear", 189.99),
    ("P003", "Ceramic Mug Set", "Home", 39.99),
    ("P004", "Desk Lamp", "Home", 59.99),
    ("P005", "Yoga Mat", "Fitness", 49.99),
    ("P006", "Water Bottle", "Fitness", 24.99),
]
CHANNELS = ["Web", "Mobile App", "Marketplace"]
REGIONS = ["West", "Central", "East", "North"]


def generate(seed: int = 42, days: int = 21) -> tuple[list[dict], list[dict]]:
    rng = random.Random(seed)
    sales, inventory = [], []
    start = date(2026, 11, 1)
    order_number = 1000

    for offset in range(days):
        current = start + timedelta(days=offset)
        for _ in range(rng.randint(8, 16)):
            product = rng.choice(PRODUCTS)
            quantity = rng.randint(1, 4)
            discount = rng.choice([0, 0, 0.05, 0.10, 0.15])
            gross = quantity * product[3]
            order_number += 1
            sales.append(
                {
                    "order_id": f"ORD-{order_number}",
                    "date_key": current.isoformat(),
                    "customer_id": f"CUST-{rng.randint(1, 80):03d}",
                    "product_id": product[0],
                    "channel_name": rng.choice(CHANNELS),
                    "region_name": rng.choice(REGIONS),
                    "quantity": quantity,
                    "gross_amount": round(gross, 2),
                    "discount_amount": round(gross * discount, 2),
                    "net_amount": round(gross * (1 - discount), 2),
                }
            )
        for product in PRODUCTS:
            units_on_hand = rng.randint(0, 180)
            inventory.append(
                {
                    "date_key": current.isoformat(),
                    "product_id": product[0],
                    "units_on_hand": units_on_hand,
                    "units_reserved": rng.randint(0, min(25, units_on_hand)),
                }
            )
    return sales, inventory


def write_csv(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def build(db_path: Path, schema_path: Path, sales: list[dict], inventory: list[dict]) -> None:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    with sqlite3.connect(db_path) as conn:
        conn.executescript(schema_path.read_text(encoding="utf-8"))
        dates = sorted({row["date_key"] for row in sales + inventory})
        conn.executemany(
            "INSERT INTO dim_date VALUES (?, ?, ?, ?)",
            [(d, date.fromisoformat(d).year, date.fromisoformat(d).month, date.fromisoformat(d).day) for d in dates],
        )
        conn.executemany("INSERT INTO dim_product VALUES (?, ?, ?, ?)", PRODUCTS)
        customers = sorted({row["customer_id"] for row in sales})
        conn.executemany(
            "INSERT INTO dim_customer VALUES (?, ?)",
            [(customer, f"Synthetic Customer {customer[-3:]}") for customer in customers],
        )
        conn.executemany(
            "INSERT INTO dim_channel VALUES (?, ?)",
            [(index + 1, name) for index, name in enumerate(CHANNELS)],
        )
        conn.executemany(
            "INSERT INTO dim_region VALUES (?, ?)",
            [(index + 1, name) for index, name in enumerate(REGIONS)],
        )
        channel_keys = {name: index + 1 for index, name in enumerate(CHANNELS)}
        region_keys = {name: index + 1 for index, name in enumerate(REGIONS)}
        conn.executemany(
            "INSERT INTO fact_sales VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            [
                (
                    r["order_id"], r["date_key"], r["customer_id"], r["product_id"],
                    channel_keys[r["channel_name"]], region_keys[r["region_name"]],
                    r["quantity"], r["gross_amount"], r["discount_amount"], r["net_amount"],
                )
                for r in sales
            ],
        )
        conn.executemany(
            "INSERT INTO fact_inventory_snapshot VALUES (?, ?, ?, ?)",
            [(r["date_key"], r["product_id"], r["units_on_hand"], r["units_reserved"]) for r in inventory],
        )


def mart_rows(db_path: Path, view: str) -> list[dict]:
    with sqlite3.connect(db_path) as conn:
        conn.row_factory = sqlite3.Row
        return [dict(row) for row in conn.execute(f"SELECT * FROM {view}")]


def run(root: Path) -> dict:
    sales, inventory = generate()
    write_csv(root / "data/fact_sales.csv", sales)
    write_csv(root / "data/fact_inventory_snapshot.csv", inventory)
    db_path = root / "output/ecommerce_warehouse.sqlite"
    build(db_path, root / "sql/schema.sql", sales, inventory)
    result = {
        "sales_rows": len(sales),
        "inventory_rows": len(inventory),
        "category_sales": mart_rows(db_path, "mart_category_sales"),
        "channel_sales": mart_rows(db_path, "mart_channel_sales"),
        "low_stock": mart_rows(db_path, "mart_low_stock"),
    }
    (root / "output/marts.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    print(json.dumps(run(args.root), indent=2))


if __name__ == "__main__":
    main()
