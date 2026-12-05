"""gui.py
PyQt6 interface for the Personal Expense Tracker.

Flow: user action -> signal -> slot (event handler) -> models/repository -> GUI feedback.
"""

from datetime import date

from PyQt6.QtCore import Qt, QRectF
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtWidgets import (
    QAbstractItemView, QComboBox, QFileDialog, QFormLayout, QGroupBox,
    QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMessageBox,
    QPushButton, QTableWidget, QTableWidgetItem, QTabWidget, QVBoxLayout, QWidget,
)

from database import DatabaseError, ExpenseRepository
from expense_manager import CATEGORIES, validate_date
from file_handler import load_expenses
from models import create_expense

PIE_COLORS = ["#4C78A8", "#F58518", "#54A24B", "#E45756", "#B279A2", "#9D755D", "#72B7B2"]


class PieChartWidget(QWidget):
    """Draws a pie chart and legend from {category: total} using QPainter."""

    def __init__(self):
        super().__init__()
        self.__data = {}
        self.setMinimumSize(520, 320)

    def set_data(self, data):
        self.__data = {k: v for k, v in data.items() if v > 0}
        self.update()          # schedules paintEvent

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        total = sum(self.__data.values())
        if total <= 0:
            painter.setFont(QFont("Sans", 12))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter,
                             "No expenses to chart.")
            return

        size = min(self.height() - 40, self.width() // 2 - 20)
        pie = QRectF(20, (self.height() - size) / 2, size, size)
        start = 90 * 16                                  # start at 12 o'clock
        items = sorted(self.__data.items(), key=lambda kv: -kv[1])
        for index, (category, value) in enumerate(items):
            span = int(round(-value / total * 360 * 16))   # clockwise
            painter.setBrush(QColor(PIE_COLORS[CATEGORIES.index(category) % len(PIE_COLORS)]
                                    if category in CATEGORIES else "#888888"))
            painter.setPen(QColor("white"))
            painter.drawPie(pie, start, span)
            start += span

        painter.setFont(QFont("Sans", 10))
        x, y = pie.right() + 30, pie.top() + 10
        for category, value in items:
            color = PIE_COLORS[CATEGORIES.index(category) % len(PIE_COLORS)] \
                if category in CATEGORIES else "#888888"
            painter.setBrush(QColor(color))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRect(int(x), int(y), 14, 14)
            painter.setPen(QColor("black"))
            painter.drawText(int(x) + 22, int(y) + 12,
                             f"{category}: {value:,.2f} ({value / total * 100:.1f}%)")
            y += 26


class MainWindow(QMainWindow):
    def __init__(self, repository):
        super().__init__()
        self.repo = repository
        self.visible_expenses = []       # Expense objects currently shown in the table
        self.editing_id = None           # id of the record loaded into the form
        self.setWindowTitle("Personal Expense Tracker")
        self.resize(1000, 640)
        self.__build_ui()
        self.refresh_table()

    # ------------------------------------------------------------ UI building
    def __build_ui(self):
        # --- input form ---
        self.amount_input = QLineEdit()
        self.amount_input.setPlaceholderText("e.g. 150 or 49.50")
        self.description_input = QLineEdit()
        self.category_input = QComboBox()
        self.category_input.addItems(CATEGORIES)
        self.date_input = QLineEdit(date.today().isoformat())

        form = QFormLayout()
        form.addRow("Amount:", self.amount_input)
        form.addRow("Description:", self.description_input)
        form.addRow("Category:", self.category_input)
        form.addRow("Date (YYYY-MM-DD):", self.date_input)

        self.add_button = QPushButton("Add Expense")
        self.update_button = QPushButton("Update Selected")
        self.clear_button = QPushButton("Clear Form")
        self.update_button.setEnabled(False)
        buttons = QHBoxLayout()
        for b in (self.add_button, self.update_button, self.clear_button):
            buttons.addWidget(b)

        form_box = QGroupBox("Expense Details")
        form_layout = QVBoxLayout(form_box)
        form_layout.addLayout(form)
        form_layout.addLayout(buttons)

        # --- search / filter bar ---
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search description...")
        self.filter_category = QComboBox()
        self.filter_category.addItem("All categories")
        self.filter_category.addItems(CATEGORIES)
        self.from_input = QLineEdit()
        self.from_input.setPlaceholderText("From YYYY-MM-DD")
        self.to_input = QLineEdit()
        self.to_input.setPlaceholderText("To YYYY-MM-DD")
        self.reset_button = QPushButton("Reset Filters")
        search_row = QHBoxLayout()
        for w in (self.search_input, self.filter_category, self.from_input,
                  self.to_input, self.reset_button):
            search_row.addWidget(w)
        search_box = QGroupBox("Search and Filter")
        search_box.setLayout(search_row)

        # --- table ---
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Date", "Description", "Category", "Amount"])
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(
            0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(
            2, QHeaderView.ResizeMode.ResizeToContents)

        self.delete_button = QPushButton("Delete Selected")
        self.delete_button.setEnabled(False)
        self.import_button = QPushButton("Import from JSON...")
        self.total_label = QLabel("Total: 0.00")
        self.total_label.setStyleSheet("font-weight: bold;")
        bottom = QHBoxLayout()
        bottom.addWidget(self.delete_button)
        bottom.addWidget(self.import_button)
        bottom.addStretch()
        bottom.addWidget(self.total_label)

        list_page = QWidget()
        lay = QVBoxLayout(list_page)
        lay.addWidget(form_box)
        lay.addWidget(search_box)
        lay.addWidget(self.table)
        lay.addLayout(bottom)

        # --- chart tab ---
        self.pie = PieChartWidget()
        self.chart_note = QLabel("")
        chart_page = QWidget()
        chart_lay = QVBoxLayout(chart_page)
        chart_lay.addWidget(self.chart_note)
        chart_lay.addWidget(self.pie, 1)

        self.tabs = QTabWidget()
        self.tabs.addTab(list_page, "Expenses")
        self.tabs.addTab(chart_page, "Pie Chart")
        self.setCentralWidget(self.tabs)
        self.statusBar().showMessage("Ready")

        # --- signals -> slots ---
        self.add_button.clicked.connect(self.on_add_clicked)
        self.update_button.clicked.connect(self.on_update_clicked)
        self.clear_button.clicked.connect(self.clear_form)
        self.delete_button.clicked.connect(self.on_delete_clicked)
        self.import_button.clicked.connect(self.on_import_clicked)
        self.reset_button.clicked.connect(self.on_reset_filters)
        self.table.itemSelectionChanged.connect(self.on_selection_changed)
        self.search_input.textChanged.connect(self.refresh_table)
        self.filter_category.currentIndexChanged.connect(self.refresh_table)
        self.from_input.editingFinished.connect(self.refresh_table)
        self.to_input.editingFinished.connect(self.refresh_table)

    # ------------------------------------------------------------ helpers
    def __error(self, title, message):
        QMessageBox.warning(self, title, message)
        self.statusBar().showMessage(message)

    def __read_form(self):
        """Build an Expense from the form. Raises ValueError on invalid input."""
        return create_expense(
            self.amount_input.text(),
            self.description_input.text(),
            self.category_input.currentText(),
            self.date_input.text(),
        )

    def clear_form(self):
        self.amount_input.clear()
        self.description_input.clear()
        self.category_input.setCurrentIndex(0)
        self.date_input.setText(date.today().isoformat())
        self.editing_id = None
        self.table.clearSelection()
        self.update_button.setEnabled(False)

    def __current_filters(self):
        category = self.filter_category.currentText()
        date_from = self.from_input.text().strip() or None
        date_to = self.to_input.text().strip() or None
        for value in (date_from, date_to):
            if value:
                validate_date(value)       # raises ValueError if bad
        return (self.search_input.text(),
                None if category == "All categories" else category,
                date_from, date_to)

    # ------------------------------------------------------------ slots
    def refresh_table(self, *_):
        try:
            text, category, d_from, d_to = self.__current_filters()
        except ValueError:
            self.statusBar().showMessage(
                "Filter dates must be real dates in YYYY-MM-DD format.")
            return
        try:
            self.visible_expenses = self.repo.search(text, category, d_from, d_to)
        except DatabaseError as error:
            self.__error("Database error", str(error))
            return

        self.table.setRowCount(len(self.visible_expenses))
        for row, expense in enumerate(self.visible_expenses):
            d, desc, cat, amount = expense.to_row()
            for col, value in enumerate((d, desc, cat, f"{amount:,.2f}")):
                item = QTableWidgetItem(value)
                if col == 3:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight |
                                          Qt.AlignmentFlag.AlignVCenter)
                self.table.setItem(row, col, item)

        total = self.repo.total(self.visible_expenses)
        self.total_label.setText(
            f"Showing {len(self.visible_expenses)} record(s) | Total: {total:,.2f}")
        summary = self.repo.summary_by_category(self.visible_expenses)
        self.pie.set_data(summary)
        self.chart_note.setText(
            f"Chart covers the {len(self.visible_expenses)} record(s) currently shown "
            "(search/filter applies).")
        self.on_selection_changed()

    def on_add_clicked(self):
        try:
            expense = self.__read_form()
        except ValueError as error:
            self.__error("Invalid input", str(error))
            return
        try:
            self.repo.add(expense)
        except DatabaseError as error:
            self.__error("Database error", str(error))
            return
        self.statusBar().showMessage("Expense recorded and saved.")
        self.clear_form()
        self.refresh_table()

    def on_selection_changed(self):
        row = self.table.currentRow()
        has_selection = bool(self.table.selectedItems()) and 0 <= row < len(self.visible_expenses)
        self.delete_button.setEnabled(has_selection)
        if has_selection:
            e = self.visible_expenses[row]
            self.editing_id = e.id
            self.amount_input.setText(f"{e.amount:.2f}")
            self.description_input.setText(e.description)
            self.category_input.setCurrentText(e.category)
            self.date_input.setText(e.date)
            self.update_button.setEnabled(True)
        else:
            self.update_button.setEnabled(False)

    def on_update_clicked(self):
        if self.editing_id is None:
            return
        try:
            expense = self.__read_form()
        except ValueError as error:
            self.__error("Invalid input", str(error))
            return
        try:
            self.repo.update(self.editing_id, expense)
        except DatabaseError as error:
            self.__error("Database error", str(error))
            return
        self.statusBar().showMessage("Expense updated.")
        self.clear_form()
        self.refresh_table()

    def on_delete_clicked(self):
        row = self.table.currentRow()
        if not (0 <= row < len(self.visible_expenses)):
            return
        expense = self.visible_expenses[row]
        answer = QMessageBox.question(
            self, "Confirm delete",
            f"Delete this expense?\n\n{expense.get_details()}",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No)
        if answer != QMessageBox.StandardButton.Yes:
            self.statusBar().showMessage("Delete cancelled.")
            return
        try:
            self.repo.delete(expense.id)
        except DatabaseError as error:
            self.__error("Database error", str(error))
            return
        self.statusBar().showMessage("Expense deleted.")
        self.clear_form()
        self.refresh_table()

    def on_reset_filters(self):
        for w in (self.search_input, self.from_input, self.to_input):
            w.blockSignals(True)
            w.clear()
            w.blockSignals(False)
        self.filter_category.setCurrentIndex(0)     # triggers refresh
        self.refresh_table()

    def on_import_clicked(self):
        """Bring in the old Exam 2 expenses.json records (all-or-nothing)."""
        path, _ = QFileDialog.getOpenFileName(
            self, "Choose expenses.json", "", "JSON files (*.json)")
        if path:
            self.import_json(path)

    def import_json(self, path):
        try:
            records = load_expenses(path)
            expenses = [create_expense(r["amount"], r["description"],
                                       r["category"], r["date"]) for r in records]
            self.repo.import_many(expenses)
        except (ValueError, OSError, DatabaseError) as error:
            self.__error("Import failed", str(error))
            return 0
        self.statusBar().showMessage(f"Imported {len(expenses)} expense(s).")
        self.refresh_table()
        return len(expenses)
