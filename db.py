"""SQLite storage and queries."""
import sqlite3
import unicodedata
from datetime import date

import config
from validation import ApiError, parse_date, parse_month


def connect():
    conn = sqlite3.connect(config.DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with connect() as c:
        # Money is stored as integer minor units (paise/cents) to avoid float errors.
        c.execute(
            """CREATE TABLE IF NOT EXISTS expenses (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                title TEXT NOT NULL,
                amount_minor INTEGER NOT NULL CHECK (amount_minor > 0),
                category TEXT NOT NULL,
                date TEXT NOT NULL,            -- ISO YYYY-MM-DD, sorts lexicographically
                note TEXT NOT NULL DEFAULT ''
            )"""
        )
        c.execute("CREATE INDEX IF NOT EXISTS idx_expenses_date ON expenses(date)")


def to_json(row):
    return {
        "id": row["id"],
        "title": row["title"],
        "amount": row["amount_minor"] / 100,
        "category": row["category"],
        "date": row["date"],
        "note": row["note"],
    }


def fold_text(s):
    """Lowercase and strip accents so 'Café' matches 'cafe' and 'CAFÉ'."""
    s = unicodedata.normalize("NFKD", s.casefold())
    return "".join(ch for ch in s if not unicodedata.combining(ch))


# ---------- create / update / delete ----------
def insert_expense(title, amount_minor, category, day, note):
    with connect() as c:
        cur = c.execute(
            "INSERT INTO expenses (title, amount_minor, category, date, note) VALUES (?,?,?,?,?)",
            (title, amount_minor, category, day, note))
        return to_json(c.execute("SELECT * FROM expenses WHERE id=?", (cur.lastrowid,)).fetchone())


def update_expense(eid, title, amount_minor, category, day, note):
    with connect() as c:
        cur = c.execute(
            "UPDATE expenses SET title=?, amount_minor=?, category=?, date=?, note=? WHERE id=?",
            (title, amount_minor, category, day, note, eid))
        if cur.rowcount == 0:
            raise ApiError("Expense not found.", 404)
        return to_json(c.execute("SELECT * FROM expenses WHERE id=?", (eid,)).fetchone())


def delete_expense(eid):
    with connect() as c:
        if c.execute("DELETE FROM expenses WHERE id=?", (eid,)).rowcount == 0:
            raise ApiError("Expense not found.", 404)


# ---------- reads ----------
def list_expenses(category="", date_from="", date_to="", text=""):
    """Filtered list (newest first) plus count and total of the filtered rows."""
    where, params = [], []
    if category:
        if category not in config.CATEGORIES:
            raise ApiError("Unknown category filter.")
        where.append("category = ?")
        params.append(category)
    if date_from:
        date_from = parse_date(date_from, "From date")
        where.append("date >= ?")
        params.append(date_from)
    if date_to:
        date_to = parse_date(date_to, "To date")
        where.append("date <= ?")
        params.append(date_to)
    if date_from and date_to and date_from > date_to:
        raise ApiError("'From' date must not be after 'To' date.")

    sql = "SELECT * FROM expenses"
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY date DESC, id DESC"
    with connect() as c:
        rows = c.execute(sql, params).fetchall()

    needle = fold_text(text.strip())
    if needle:  # partial, case- and accent-insensitive title match (done in Python)
        rows = [r for r in rows if needle in fold_text(r["title"])]
    return {
        "expenses": [to_json(r) for r in rows],
        "count": len(rows),
        "total": sum(r["amount_minor"] for r in rows) / 100,
    }


def month_summary(month=""):
    """Total and per-category breakdown for a YYYY-MM month (default: current month)."""
    first = parse_month(month) if month else date.today().replace(day=1)
    nxt = date(first.year + (first.month == 12), first.month % 12 + 1, 1)
    with connect() as c:
        rows = c.execute(
            "SELECT category, SUM(amount_minor) AS s, COUNT(*) AS n FROM expenses "
            "WHERE date >= ? AND date < ? GROUP BY category",
            (first.isoformat(), nxt.isoformat())).fetchall()
    by = {r["category"]: r for r in rows}
    breakdown = [{"category": k, "total": by[k]["s"] / 100, "count": by[k]["n"]}
                 for k in config.CATEGORIES if k in by]
    breakdown.sort(key=lambda b: -b["total"])
    return {
        "month": first.strftime("%Y-%m"),
        "label": first.strftime("%B %Y"),
        "total": sum(r["s"] for r in rows) / 100,
        "count": sum(r["n"] for r in rows),
        "breakdown": breakdown,
    }
