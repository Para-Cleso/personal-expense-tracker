"""models.py
Business objects for the Personal Expense Tracker (OOP layer).

Expense is an abstract base class. StandardExpense and BillExpense inherit
from it and describe themselves differently (polymorphism).
"""

from abc import ABC, abstractmethod

from expense_manager import CATEGORIES, parse_amount, validate_date


class Expense(ABC):
    """One expense record. Validates its data when it is created."""

    def __init__(self, amount, description, category, expense_date, expense_id=None):
        if isinstance(amount, str):
            amount = parse_amount(amount)          # reuse Exam 2 validator
        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")
        if not description or not description.strip():
            raise ValueError("Description cannot be blank.")
        if category not in CATEGORIES:
            raise ValueError("Please select a valid category.")

        self.__id = expense_id                     # private (name-mangled)
        self.__amount = round(float(amount), 2)
        self.__description = description.strip()
        self.__category = category
        self.__date = validate_date(expense_date)

    # Read-only properties expose the private attributes.
    @property
    def id(self):
        return self.__id

    @property
    def amount(self):
        return self.__amount

    @property
    def description(self):
        return self.__description

    @property
    def category(self):
        return self.__category

    @property
    def date(self):
        return self.__date

    def to_row(self):
        """Values in the order shown in the GUI table."""
        return (self.date, self.description, self.category, self.amount)

    @abstractmethod
    def get_details(self):
        """Return a one-line description. Each subclass words it differently."""


class StandardExpense(Expense):
    def get_details(self):
        return f"{self.date} | {self.description} | {self.category} | {self.amount:,.2f}"


class BillExpense(Expense):
    def get_details(self):
        return f"{self.date} | BILL: {self.description} | {self.amount:,.2f}"


def create_expense(amount, description, category, expense_date, expense_id=None):
    """Factory: Bills become BillExpense, everything else StandardExpense."""
    cls = BillExpense if category == "Bills" else StandardExpense
    return cls(amount, description, category, expense_date, expense_id)
