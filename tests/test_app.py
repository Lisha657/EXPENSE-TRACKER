"""Run from the project folder:  python -m unittest discover -s tests -v"""
import os
import sys
import tempfile
import unittest
from datetime import date

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import config  # noqa: E402
import db  # noqa: E402
from validation import ApiError, validate_expense  # noqa: E402


def good(**over):
    d = {"title": "Coffee", "amount": 100, "category": "Food", "date": "2026-12-04"}
    d.update(over)
    return d


class ValidationTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(validate_expense(good(amount="250.50", note=" hi ")),
                         ("Coffee", 25050, "Food", "2026-12-04", "hi"))

    def test_date_defaults_to_today(self):
        self.assertEqual(validate_expense(good(date=None))[3], date.today().isoformat())

    def test_rejects_bad_input(self):
        bad = [good(title="  "), good(title="x" * 101), good(amount=0), good(amount=-5),
               good(amount="abc"), good(amount="NaN"), good(amount=1.234), good(amount=True),
               good(amount=None), good(amount=10**10), good(category="Nope"),
               good(date="2026-02-30"), good(date="04-12-2026"), good(date=5),
               good(date="1800-01-01"), good(note="n" * 2001), good(note=5), "not a dict"]
        for payload in bad:
            with self.subTest(payload=payload):
                with self.assertRaises(ApiError):
                    validate_expense(payload)


class DbTests(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".db")
        os.close(fd)
        config.DB_PATH = self.path
        db.init_db()

    def tearDown(self):
        os.remove(self.path)

    def add(self, **over):
        return db.insert_expense(*validate_expense(good(**over)))

    def test_sorted_newest_first(self):
        self.add(title="old", date="2026-01-01")
        self.add(title="new", date="2026-12-01")
        self.add(title="mid", date="2026-06-01")
        titles = [e["title"] for e in db.list_expenses()["expenses"]]
        self.assertEqual(titles, ["new", "mid", "old"])

    def test_empty(self):
        r = db.list_expenses()
        self.assertEqual((r["expenses"], r["count"], r["total"]), ([], 0, 0))
        s = db.month_summary()
        self.assertEqual((s["total"], s["breakdown"]), (0, []))

    def test_accent_and_case_insensitive_search(self):
        self.add(title="Café Latte")
        for term in ("cafe", "CAFÉ", "café", "latte", "é L"):
            with self.subTest(term=term):
                self.assertEqual(db.list_expenses(text=term)["count"], 1)
        self.assertEqual(db.list_expenses(text="tea")["count"], 0)

    def test_percent_and_underscore_are_literal(self):
        self.add(title="100% sale_")
        self.add(title="other")
        self.assertEqual(db.list_expenses(text="%")["count"], 1)
        self.assertEqual(db.list_expenses(text="_")["count"], 1)

    def test_filters_combine_and_dates_inclusive(self):
        self.add(title="a", category="Food", date="2026-03-01")
        self.add(title="b", category="Food", date="2026-03-31")
        self.add(title="c", category="Bills", date="2026-03-15")
        self.assertEqual(db.list_expenses(category="Food")["count"], 2)
        self.assertEqual(db.list_expenses(date_from="2026-03-01", date_to="2026-03-31")["count"], 3)
        self.assertEqual(db.list_expenses(date_from="2026-03-31", date_to="2026-03-31")["count"], 1)
        self.assertEqual(db.list_expenses(category="Food", date_from="2026-03-02")["count"], 1)
        self.assertEqual(db.list_expenses(date_from="2026-03-02", text="c")["count"], 1)

    def test_bad_ranges_and_filters(self):
        with self.assertRaises(ApiError):
            db.list_expenses(date_from="2026-03-02", date_to="2026-03-01")
        with self.assertRaises(ApiError):
            db.list_expenses(date_from="nope")
        with self.assertRaises(ApiError):
            db.list_expenses(category="Nope")

    def test_filtered_total(self):
        self.add(amount="10.10", category="Food")
        self.add(amount="20.20", category="Food")
        self.add(amount="5", category="Bills")
        r = db.list_expenses(category="Food")
        self.assertEqual((r["count"], r["total"]), (2, 30.30))

    def test_update_delete_and_missing(self):
        e = self.add()
        out = db.update_expense(e["id"], *validate_expense(good(title="Latte", amount=300)))
        self.assertEqual((out["title"], out["amount"]), ("Latte", 300))
        db.delete_expense(e["id"])
        for call in (lambda: db.delete_expense(e["id"]),
                     lambda: db.update_expense(e["id"], *validate_expense(good()))):
            with self.assertRaises(ApiError) as cm:
                call()
            self.assertEqual(cm.exception.status, 404)

    def test_month_summary_and_picker(self):
        today = date.today()
        this = today.replace(day=15).isoformat()
        self.add(amount=100, category="Food", date=this)
        self.add(amount=50, category="Bills", date=this)
        self.add(amount=999, category="Food", date="2020-01-10")
        s = db.month_summary()
        self.assertEqual((s["month"], s["total"], s["count"]), (today.strftime("%Y-%m"), 150, 2))
        self.assertEqual([b["category"] for b in s["breakdown"]], ["Food", "Bills"])
        old = db.month_summary("2020-01")
        self.assertEqual((old["total"], old["label"]), (999, "January 2020"))
        with self.assertRaises(ApiError):
            db.month_summary("2020-13")

    def test_december_rollover(self):
        self.add(amount=10, date="2026-12-31")
        self.add(amount=20, date="2027-01-01")
        self.assertEqual(db.month_summary("2026-12")["total"], 10)
        self.assertEqual(db.month_summary("2027-01")["total"], 20)

    def test_money_is_exact(self):
        for _ in range(10):
            self.add(amount="0.10", date="2026-05-05")
        self.assertEqual(db.month_summary("2026-05")["total"], 1.0)


if __name__ == "__main__":
    unittest.main()
