"""database.py
SQLite storage for expenses (repository class).

Every method opens a short-lived connection through __connect(): the block
commits on success, rolls back if an exception is raised, and always closes.
"""

import sqlite3
from contextlib import contextmanager

from expense_manager import CATEGORIES
from models import create_expense

SCHEMA = """
CREATE TABLE IF NOT EXISTS categories (
    category_id INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS expenses (
    expense_id   INTEGER PRIMARY KEY AUTOINCREMENT,
    amount       REAL    NOT NULL CHECK (amount > 0),
    description  TEXT    NOT NULL CHECK (length(trim(description)) > 0),
    category_id  INTEGER NOT NULL,
    expense_date TEXT    NOT NULL,
    FOREIGN KEY (category_id) REFERENCES categories(category_id)
);
"""

SELECT_BASE = """
SELECT e.expense_id, e.amount, e.description, c.name, e.expense_date
FROM expenses e JOIN categories c ON c.category_id = e.category_id
"""


class DatabaseError(Exception):
    """Raised with a readable message when a database operation fails."""


class ExpenseRepository:
    def __init__(self, db_path="expenses.db"):
        self.__db_path = db_path
        self.__create_tables()

    @contextmanager
    def __connect(self):
        """Open a connection; commit on success, roll back on error, always close."""
        conn = sqlite3.connect(self.__db_path)
        try:
            conn.execute("PRAGMA foreign_keys = ON")
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def __create_tables(self):
        try:
            with self.__connect() as conn:
                conn.executescript(SCHEMA)
                conn.executemany(
                    "INSERT OR IGNORE INTO categories(name) VALUES (?)",
                    [(c,) for c in CATEGORIES],
                )
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not set up the database: {error}")

    # ---------- CREATE ----------
    def add(self, expense):
        try:
            with self.__connect() as conn:
                cur = conn.execute(
                    """INSERT INTO expenses(amount, description, category_id, expense_date)
                       VALUES (?, ?, (SELECT category_id FROM categories WHERE name = ?), ?)""",
                    (expense.amount, expense.description, expense.category, expense.date),
                )
                return cur.lastrowid
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not save the expense: {error}")

    # ---------- READ / SEARCH ----------
    def search(self, text="", category=None, date_from=None, date_to=None):
        """Return Expense objects. All filters are optional and combined with AND."""
        sql = SELECT_BASE + " WHERE 1=1"
        params = []
        if text and text.strip():
            sql += " AND e.description LIKE ? ESCAPE '\\'"
            safe = text.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            params.append(f"%{safe}%")
        if category:
            sql += " AND c.name = ?"
            params.append(category)
        if date_from:
            sql += " AND e.expense_date >= ?"
            params.append(date_from)
        if date_to:
            sql += " AND e.expense_date <= ?"
            params.append(date_to)
        sql += " ORDER BY e.expense_date DESC, e.expense_id DESC"
        try:
            with self.__connect() as conn:
                rows = conn.execute(sql, params).fetchall()
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not read expenses: {error}")
        return [create_expense(r[1], r[2], r[3], r[4], expense_id=r[0]) for r in rows]

    def list_all(self):
        return self.search()

    def get(self, expense_id):
        try:
            with self.__connect() as conn:
                r = conn.execute(SELECT_BASE + " WHERE e.expense_id = ?", (expense_id,)).fetchone()
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not read the expense: {error}")
        return create_expense(r[1], r[2], r[3], r[4], expense_id=r[0]) if r else None

    # ---------- UPDATE ----------
    def update(self, expense_id, expense):
        try:
            with self.__connect() as conn:
                cur = conn.execute(
                    """UPDATE expenses
                       SET amount = ?, description = ?, expense_date = ?,
                           category_id = (SELECT category_id FROM categories WHERE name = ?)
                       WHERE expense_id = ?""",
                    (expense.amount, expense.description, expense.date,
                     expense.category, expense_id),
                )
                if cur.rowcount == 0:
                    raise DatabaseError("That expense no longer exists.")
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not update the expense: {error}")

    # ---------- DELETE ----------
    def delete(self, expense_id):
        try:
            with self.__connect() as conn:
                cur = conn.execute("DELETE FROM expenses WHERE expense_id = ?", (expense_id,))
                if cur.rowcount == 0:
                    raise DatabaseError("That expense no longer exists.")
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not delete the expense: {error}")

    # ---------- AGGREGATES ----------
    def total(self, expenses=None):
        return sum(e.amount for e in (expenses if expenses is not None else self.list_all()))

    def summary_by_category(self, expenses=None):
        """{category: total}. Uses the given (filtered) list, or all rows."""
        if expenses is None:
            expenses = self.list_all()
        result = {}
        for e in expenses:
            result[e.category] = round(result.get(e.category, 0) + e.amount, 2)
        return result

    def count(self):
        try:
            with self.__connect() as conn:
                return conn.execute("SELECT COUNT(*) FROM expenses").fetchone()[0]
        except sqlite3.Error as error:
            raise DatabaseError(f"Could not count expenses: {error}")

    def import_many(self, expenses):
        """Insert several expenses in ONE transaction (all or nothing)."""
        try:
            with self.__connect() as conn:
                conn.executemany(
                    """INSERT INTO expenses(amount, description, category_id, expense_date)
                       VALUES (?, ?, (SELECT category_id FROM categories WHERE name = ?), ?)""",
                    [(e.amount, e.description, e.category, e.date) for e in expenses],
                )
        except sqlite3.Error as error:
            raise DatabaseError(f"Import failed and was rolled back: {error}")
