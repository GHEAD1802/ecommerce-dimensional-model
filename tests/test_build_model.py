import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from build_model import build, generate, mart_rows  # noqa: E402


class EcommerceModelTests(unittest.TestCase):
    def test_generator_deterministic_and_amounts_reconcile(self):
        first = generate(seed=3, days=4)
        second = generate(seed=3, days=4)
        self.assertEqual(first, second)
        for row in first[0]:
            self.assertAlmostEqual(
                row["gross_amount"] - row["discount_amount"], row["net_amount"], places=2
            )

    def test_star_schema_marts(self):
        sales, inventory = generate(seed=5, days=7)
        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "shop.sqlite"
            build(db, ROOT / "sql/schema.sql", sales, inventory)
            categories = mart_rows(db, "mart_category_sales")
            channels = mart_rows(db, "mart_channel_sales")
            with sqlite3.connect(db) as conn:
                fact_count = conn.execute("SELECT COUNT(*) FROM fact_sales").fetchone()[0]
        self.assertEqual(fact_count, len(sales))
        self.assertTrue(categories)
        self.assertEqual(len(channels), 3)


if __name__ == "__main__":
    unittest.main()
