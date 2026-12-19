"""Everything that touches the database or the data itself. No UI code here."""

import csv
import sqlite3
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

# Amounts are stored as whole fils (1 JD = 1000 fils).
# Floats give you things like 0.1 + 0.2 = 0.30000000000000004, not great for money.
FILS = 1000

CATEGORIES = ["Food", "Transport", "Bills", "Shopping", "Health", "Fun", "Other"]

# Kept in the home folder so the data survives when the exe is moved or updated
DEFAULT_DB = Path.home() / ".expense_tracker.db"


def parse_amount(text):
    """Turn user input like '3.5' into fils. Raises ValueError if it makes no sense."""
    try:
        value = Decimal(text.strip())
    except InvalidOperation:
        raise ValueError("Amount must be a number") from None

    if not value.is_finite() or value <= 0:
        raise ValueError("Amount must be more than zero")
    if value > 1_000_000_000:
        raise ValueError("Amount is too large")
    if value != value.quantize(Decimal("0.001")):
        raise ValueError("Use at most 3 decimal places")

    return int(value * FILS)


def format_amount(fils):
    return f"{fils // FILS:,}.{fils % FILS:03d}"


def parse_date(text):
    try:
        return date.fromisoformat(text.strip()).isoformat()
    except ValueError:
        raise ValueError("Date must look like 2026-01-31") from None


class ExpenseStore:
    def __init__(self, path=DEFAULT_DB):
        self.db = sqlite3.connect(path)
        self.db.execute(
            """
            CREATE TABLE IF NOT EXISTS expenses (
                id       INTEGER PRIMARY KEY,
                day      TEXT NOT NULL,
                category TEXT NOT NULL,
                amount   INTEGER NOT NULL,
                note     TEXT NOT NULL DEFAULT ''
            )
            """
        )
        self.db.commit()

    def add(self, day, category, amount, note=""):
        with self.db:
            cur = self.db.execute(
                "INSERT INTO expenses (day, category, amount, note) VALUES (?, ?, ?, ?)",
                (day, category, amount, note),
            )
        return cur.lastrowid

    def update(self, expense_id, day, category, amount, note=""):
        with self.db:
            self.db.execute(
                "UPDATE expenses SET day=?, category=?, amount=?, note=? WHERE id=?",
                (day, category, amount, note, expense_id),
            )

    def delete(self, expense_id):
        with self.db:
            self.db.execute("DELETE FROM expenses WHERE id=?", (expense_id,))

    def get(self, expense_id):
        return self.db.execute(
            "SELECT id, day, category, amount, note FROM expenses WHERE id=?",
            (expense_id,),
        ).fetchone()

    def list(self, month=None):
        """Newest first. month is 'YYYY-MM', or None for everything."""
        query = "SELECT id, day, category, amount, note FROM expenses"
        args = ()
        if month:
            query += " WHERE substr(day, 1, 7) = ?"
            args = (month,)
        query += " ORDER BY day DESC, id DESC"
        return self.db.execute(query, args).fetchall()

    def months(self):
        rows = self.db.execute(
            "SELECT DISTINCT substr(day, 1, 7) FROM expenses ORDER BY 1 DESC"
        )
        return [r[0] for r in rows]

    def totals_by_category(self, month=None):
        totals = {}
        for _, _, category, amount, _ in self.list(month):
            totals[category] = totals.get(category, 0) + amount
        # biggest first
        return sorted(totals.items(), key=lambda item: item[1], reverse=True)

    def export_csv(self, path, month=None):
        # utf-8-sig so Excel shows Arabic notes correctly
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["date", "category", "amount", "note"])
            for _, day, category, amount, note in self.list(month):
                # a note starting with = would be run as a formula by Excel
                if note.startswith(("=", "+", "-", "@")):
                    note = "'" + note
                writer.writerow([day, category, f"{amount / FILS:.3f}", note])

    def close(self):
        self.db.close()
