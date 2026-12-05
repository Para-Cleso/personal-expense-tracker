"""test_app.py
Automated tests for models.py, database.py and gui.py.
Run with:  python -m unittest test_app -v
(GUI tests run headless: QT_QPA_PLATFORM=offscreen is set below.)
"""

import json
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt6.QtWidgets import QApplication, QMessageBox

from database import DatabaseError, ExpenseRepository
from gui import MainWindow
from models import BillExpense, Expense, StandardExpense, create_expense

app = QApplication.instance() or QApplication([])


class RepoCase(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.folder.name, "test.db")
        self.repo = ExpenseRepository(self.db_path)

    def tearDown(self):
        self.folder.cleanup()


class TestModels(unittest.TestCase):
    def test_M01_abstract_base_cannot_be_created(self):
        with self.assertRaises(TypeError):
            Expense(10, "x", "Food", "2026-11-13")

    def test_M02_factory_and_polymorphism(self):
        a = create_expense(100, "Lunch", "Food", "2026-11-13")
        b = create_expense(900, "Electric", "Bills", "2026-11-13")
        self.assertIsInstance(a, StandardExpense)
        self.assertIsInstance(b, BillExpense)
        self.assertNotEqual(a.get_details().split("|")[1], b.get_details().split("|")[1])
        self.assertIn("BILL", b.get_details())

    def test_M03_encapsulation_properties_read_only(self):
        e = create_expense(100, "Lunch", "Food", "2026-11-13")
        with self.assertRaises(AttributeError):
            e.amount = 5

    def test_M04_invalid_values_rejected(self):
        for args in [(0, "x", "Food", "2026-11-13"),
                     (10, "  ", "Food", "2026-11-13"),
                     (10, "x", "Fitness", "2026-11-13"),
                     (10, "x", "Food", "2026-02-30")]:
            with self.assertRaises(ValueError):
                create_expense(*args)


class TestRepository(RepoCase):
    def test_R01_add_and_read(self):
        new_id = self.repo.add(create_expense(150, "Mouse", "Technology", "2026-11-13"))
        got = self.repo.get(new_id)
        self.assertEqual((got.description, got.amount, got.category), ("Mouse", 150, "Technology"))

    def test_R02_update(self):
        i = self.repo.add(create_expense(150, "Mouse", "Technology", "2026-11-13"))
        self.repo.update(i, create_expense(175.5, "Keyboard", "Technology", "2026-11-14"))
        got = self.repo.get(i)
        self.assertEqual((got.description, got.amount, got.date), ("Keyboard", 175.5, "2026-11-14"))

    def test_R03_delete(self):
        i = self.repo.add(create_expense(50, "Snack", "Food", "2026-11-13"))
        self.repo.delete(i)
        self.assertIsNone(self.repo.get(i))
        self.assertEqual(self.repo.count(), 0)

    def test_R04_delete_missing_raises(self):
        with self.assertRaises(DatabaseError):
            self.repo.delete(9999)

    def test_R05_search_text_category_dates(self):
        self.repo.add(create_expense(100, "Lunch at canteen", "Food", "2026-11-10"))
        self.repo.add(create_expense(50, "Dinner", "Food", "2026-11-12"))
        self.repo.add(create_expense(200, "Laptop repair", "Technology", "2026-11-12"))
        self.assertEqual(len(self.repo.search("lunch")), 1)             # case-insensitive
        self.assertEqual(len(self.repo.search(category="Food")), 2)
        self.assertEqual(len(self.repo.search(date_from="2026-11-11")), 2)
        self.assertEqual(len(self.repo.search(date_to="2026-11-10")), 1)
        self.assertEqual(len(self.repo.search("zzz")), 0)

    def test_R06_search_wildcards_and_injection_are_literal(self):
        self.repo.add(create_expense(10, "100% cotton", "Other", "2026-11-10"))
        self.repo.add(create_expense(10, "Plain", "Other", "2026-11-10"))
        self.assertEqual(len(self.repo.search("%")), 1)                 # not "match everything"
        self.assertEqual(len(self.repo.search("'; DROP TABLE expenses;--")), 0)
        self.assertEqual(self.repo.count(), 2)

    def test_R07_summary_and_total(self):
        self.repo.add(create_expense(100, "Lunch", "Food", "2026-11-10"))
        self.repo.add(create_expense(50, "Dinner", "Food", "2026-11-11"))
        self.repo.add(create_expense(200, "Laptop repair", "Technology", "2026-11-12"))
        self.assertEqual(self.repo.summary_by_category(), {"Food": 150, "Technology": 200})
        self.assertEqual(self.repo.total(), 350)

    def test_R08_data_persists_after_reopen(self):
        self.repo.add(create_expense(10, "Charger", "Technology", "2026-11-10"))
        again = ExpenseRepository(self.db_path)
        self.assertEqual(again.count(), 1)

    def test_R12_every_category_can_be_saved_and_summarized(self):
        from expense_manager import CATEGORIES
        self.assertEqual(CATEGORIES, ("Food", "Transportation", "Technology", "Bills",
                                      "Entertainment", "Health", "Other"))
        for n, category in enumerate(CATEGORIES, start=1):
            self.repo.add(create_expense(n * 10, "item", category, "2026-11-10"))
        self.assertEqual(self.repo.summary_by_category(),
                         {c: n * 10 for n, c in enumerate(CATEGORIES, start=1)})

    def test_R09_check_constraint_blocks_bad_row(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO expenses(amount, description, category_id, "
                             "expense_date) VALUES (-5, 'x', 1, '2026-11-10')")

    def test_R10_foreign_key_enforced(self):
        with closing(sqlite3.connect(self.db_path)) as conn:
            conn.execute("PRAGMA foreign_keys = ON")
            with self.assertRaises(sqlite3.IntegrityError):
                conn.execute("INSERT INTO expenses(amount, description, category_id, "
                             "expense_date) VALUES (5, 'x', 999, '2026-11-10')")

    def test_R11_import_many_rolls_back_on_failure(self):
        good = create_expense(10, "ok", "Food", "2026-11-10")
        bad = create_expense(10, "bad", "Food", "2026-11-10")
        bad._Expense__category = "NoSuchCategory"       # force FK/NOT NULL failure
        with self.assertRaises(DatabaseError):
            self.repo.import_many([good, bad])
        self.assertEqual(self.repo.count(), 0)          # nothing partial saved


class TestGui(RepoCase):
    def setUp(self):
        super().setUp()
        self.win = MainWindow(self.repo)
        patcher = mock.patch.object(QMessageBox, "warning")
        self.warning = patcher.start()
        self.addCleanup(patcher.stop)

    def fill(self, amount, desc, cat_index=0, when="2026-11-13"):
        self.win.amount_input.setText(amount)
        self.win.description_input.setText(desc)
        self.win.category_input.setCurrentIndex(cat_index)
        self.win.date_input.setText(when)

    def test_G01_add_via_button_updates_table_and_total(self):
        self.fill("150", "Lunch")
        self.win.add_button.click()
        self.assertEqual(self.repo.count(), 1)
        self.assertEqual(self.win.table.rowCount(), 1)
        self.assertIn("150.00", self.win.total_label.text())

    def test_G02_invalid_amount_shows_error_and_saves_nothing(self):
        self.fill("abc", "Lunch")
        self.win.add_button.click()
        self.warning.assert_called_once()
        self.assertEqual(self.repo.count(), 0)

    def test_G03_delete_asks_confirmation(self):
        self.fill("150", "Lunch")
        self.win.add_button.click()
        self.win.table.selectRow(0)
        with mock.patch.object(QMessageBox, "question",
                               return_value=QMessageBox.StandardButton.No):
            self.win.delete_button.click()
        self.assertEqual(self.repo.count(), 1)           # cancelled
        with mock.patch.object(QMessageBox, "question",
                               return_value=QMessageBox.StandardButton.Yes):
            self.win.delete_button.click()
        self.assertEqual(self.repo.count(), 0)
        self.assertEqual(self.win.table.rowCount(), 0)

    def test_G04_search_box_filters_table(self):
        for amt, desc in (("10", "Lunch"), ("20", "Dinner"), ("30", "Lunch box")):
            self.fill(amt, desc)
            self.win.add_button.click()
        self.win.search_input.setText("lunch")
        self.assertEqual(self.win.table.rowCount(), 2)
        self.win.reset_button.click()
        self.assertEqual(self.win.table.rowCount(), 3)

    def test_G05_update_selected(self):
        self.fill("150", "Lunch")
        self.win.add_button.click()
        self.win.table.selectRow(0)
        self.assertEqual(self.win.description_input.text(), "Lunch")
        self.win.description_input.setText("Late lunch")
        self.win.update_button.click()
        self.assertEqual(self.repo.list_all()[0].description, "Late lunch")

    def test_G06_pie_chart_data_follows_filter(self):
        self.fill("100", "Lunch", 0)
        self.win.add_button.click()
        self.fill("300", "Laptop repair", 2)
        self.win.add_button.click()
        self.assertEqual(self.win.pie._PieChartWidget__data, {"Food": 100, "Technology": 300})
        self.win.filter_category.setCurrentText("Food")
        self.assertEqual(self.win.pie._PieChartWidget__data, {"Food": 100})

    def test_G07_import_json(self):
        path = os.path.join(self.folder.name, "old.json")
        with open(path, "w", encoding="utf-8") as f:
            json.dump([{"amount": 150.0, "description": "USB cable",
                        "category": "Technology", "date": "2026-11-13"}], f)
        self.assertEqual(self.win.import_json(path), 1)
        self.assertEqual(self.repo.count(), 1)

    def test_G08_import_damaged_json_rejected(self):
        path = os.path.join(self.folder.name, "bad.json")
        with open(path, "w", encoding="utf-8") as f:
            f.write("{ not json")
        self.assertEqual(self.win.import_json(path), 0)
        self.warning.assert_called_once()
        self.assertEqual(self.repo.count(), 0)


if __name__ == "__main__":
    unittest.main()
