"""main.py
Entry point for the PyQt6 Personal Expense Tracker.
Run with: python main.py
"""

import os
import sys

from PyQt6.QtWidgets import QApplication

from database import ExpenseRepository
from gui import MainWindow

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "expenses.db")


def main():
    app = QApplication(sys.argv)
    window = MainWindow(ExpenseRepository(DB_FILE))
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
