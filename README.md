# Personal Expense Tracker (PyQt6 + SQLite + OOP)
## CS 26 – Exam 3: Technical Documentation

---

## 1. Project Information

| Field | Details |
|---|---|
| Project title | Personal Expense Tracker (GUI version) |
| Course | CS 26 – Software Development Fundamentals |
| Examination | Exam 3 – Technical Documentation (Weeks 6–7) |
| Submission date | December 6, 2026 |
| Python version | Python 3.14.9 |
| PyQt version | PyQt 6.12.1 |
| SQLite | Python standard-library `sqlite3` module |
| Operating system | CachyOS Linux |
| Development tools | VS Code, `unittest` |

**Relationship to Exam 2.** This project is the Exam 2 console Personal Expense Tracker, upgraded in three ways: (1) the console menu was replaced by a PyQt6 desktop window, (2) JSON file storage was replaced by an SQLite database, and (3) the dictionaries used for expenses were replaced by classes. The Exam 2 modules `expense_manager.py` (validation functions and the `CATEGORIES` tuple) and `file_handler.py` (JSON loading) are reused; only the category list was changed (see Section 5.1). `file_handler.py` is now used only by the "Import from JSON" feature. New features: **delete, search/filter, update, and a pie chart**.

---

## 2. System Overview and Objectives

### 2.1 Problem Description

Many people lose track of where their money goes because expenses are recorded manually or inconsistently. They cannot easily see which categories take most of their spending, find a past transaction, or fix a mistaken entry. The console version of this program (Exam 2) solved recording and summarizing, but it could not delete or correct records, could not search, offered no visual summary, and stored data in a JSON file that is rewritten as a whole on every save.

### 2.2 Intended Users

- **An individual (student or household member)** who records daily expenses on a local computer.
- Single-user, single-computer use. Multi-user access is outside the scope.

### 2.3 Objectives

1. Record expenses (amount, description, category, date) through a graphical form with validation.
2. Store records persistently in an SQLite database with enforced constraints.
3. Let users find records by description text, category, and date range.
4. Let users correct records (update) and remove records (delete, with confirmation).
5. Show spending by category as a pie chart that follows the current search/filter.
6. Organize the code with object-oriented design (encapsulation, inheritance, polymorphism) and verify it with automated tests.

### 2.4 Key Features, Input–Process–Output

| Input | Process | Output |
|---|---|---|
| Amount, description, category, date typed into the form | Validate, create an `Expense` object, `INSERT` into SQLite | New row in the table, updated total, status message |
| Search text, category filter, date range | Build a parameterized `SELECT … WHERE …` | Table shows only matching records; total and chart update |
| Selected row edited in the form | Validate, `UPDATE` the row | Table shows corrected values |
| Selected row + confirmation | `DELETE` the row | Row removed; total and chart update |
| Visible records | Sum amounts per category | Pie chart with legend (amount and percent) |
| Old `expenses.json` file | Validate records, insert all in one transaction | Records appear in the table |
| Invalid input / database failure | Exception is caught in the GUI | Message box and status-bar text |

---

## 3. Functional Requirements and Workflow

### 3.1 Functional Requirements and Status

| ID | Requirement | Status |
|---|---|---|
| FR-01 | Add an expense with validated amount, description, category, date | **Completed** |
| FR-02 | Display all expenses in a table with running total and record count | **Completed** |
| FR-03 | Search by description (case-insensitive), filter by category and date range | **Completed** |
| FR-04 | Update an existing expense | **Completed** |
| FR-05 | Delete an expense after confirmation | **Completed** |
| FR-06 | Pie chart of spending per category (follows the active filter) | **Completed** |
| FR-07 | Persist data in SQLite between runs | **Completed** |
| FR-08 | Import Exam 2 `expenses.json` records (all-or-nothing) | **Completed** |
| FR-09 | Show errors to the user without crashing | **Completed** |
| FR-10 | Export to CSV/Excel, monthly/yearly reports | **Not implemented** (future enhancement) |

### 3.2 User Workflow Summary

1. Start the program: `main.py` creates the database (if needed) and opens the window, which loads all saved expenses.
2. **Add:** fill in the form and click *Add Expense*.
3. **Find:** type in the search box, or choose a category or date range; the table, total and pie chart follow.
4. **Correct:** select a row, edit the form, click *Update Selected*.
5. **Delete:** select a row, click *Delete Selected*, confirm.
6. **View chart:** open the *Pie Chart* tab.
7. Close the window; all data remains in `expenses.db`.

Step-by-step transaction workflows are given in Section 4.1 (adding an expense) and Section 7.2 (deleting an expense).

### 3.3 Project Structure

```text
expense_tracker/
├── main.py                  # starts the Qt application
├── gui.py                   # PyQt6 window, pie chart widget, event handlers
├── models.py                # Expense classes (OOP)
├── database.py              # ExpenseRepository (SQLite CRUD)
├── expense_manager.py       # Exam 2: CATEGORIES, parse_amount, validate_date (reused)
├── file_handler.py          # Exam 2: JSON load/save (used by Import)
├── test_app.py              # tests for models, database, GUI (new)
├── test_expense_manager.py  # Exam 2 tests (still pass)
├── expenses.db              # created automatically on first run
└── screenshots/
```

| File | Purpose |
|---|---|
| `main.py` | Creates `QApplication`, the repository, and the main window. |
| `gui.py` | Defines `MainWindow` (form, filters, table, tabs) and `PieChartWidget`. |
| `models.py` | Defines `Expense` (abstract), `StandardExpense`, `BillExpense`, and the `create_expense()` factory. |
| `database.py` | Defines `ExpenseRepository` and `DatabaseError`; contains all SQL. |
| `expense_manager.py` / `file_handler.py` | Reused Exam 2 validation and JSON reading. |

The Exam 2 console `main.py` is **not** part of this version; it was replaced by the GUI entry point.

---

## 4. OOP Design

### 4.1 Classes, Attributes, and Methods

#### Class relationships

```text
Expense (abstract base class)            <- models.py
├── StandardExpense
└── BillExpense

create_expense()  --creates-->  StandardExpense | BillExpense

ExpenseRepository  --reads/writes-->  SQLite (expenses.db)
        |  returns / accepts Expense objects
        v
MainWindow (QMainWindow)  --uses-->  ExpenseRepository
        |  contains
        +-- PieChartWidget (QWidget)
```

The layers are separated on purpose: the **models** know the business rules, the **repository** is the only code that talks to SQLite, and the **window** only handles user interaction. A change in one layer (for example, replacing SQLite) does not require rewriting the others.

#### Classes, attributes, and methods

| Class | Key attributes | Key methods | Responsibility |
|---|---|---|---|
| `Expense` (abstract) | `__id`, `__amount`, `__description`, `__category`, `__date` (private) | `__init__`, properties `id/amount/description/category/date`, `to_row()`, abstract `get_details()` | Validates and holds one expense; defines what every expense type must provide. |
| `StandardExpense` | inherited | `get_details()` | Describes ordinary expenses. |
| `BillExpense` | inherited | `get_details()` | Describes expenses in the *Bills* category with a `BILL:` label. |
| `ExpenseRepository` | `__db_path` | `add`, `search`, `list_all`, `get`, `update`, `delete`, `total`, `summary_by_category`, `count`, `import_many` | All SQLite access and transactions. |
| `DatabaseError` | – | – | A readable error raised when SQLite fails. |
| `MainWindow` | `repo`, `visible_expenses`, `editing_id`, form/filter widgets | `refresh_table`, `on_add_clicked`, `on_update_clicked`, `on_delete_clicked`, `on_selection_changed`, `on_reset_filters`, `import_json` | GUI events; calls models and repository; shows feedback. |
| `PieChartWidget` | `__data` | `set_data`, `paintEvent` | Draws the pie and legend with `QPainter`. |

#### Objects and constructors

`Expense.__init__` is the constructor. It validates every value *before* the object exists, so an invalid `Expense` can never be created:

```python
class Expense(ABC):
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
```

Objects are created through a small factory function, which chooses the subclass:

```python
def create_expense(amount, description, category, expense_date, expense_id=None):
    cls = BillExpense if category == "Bills" else StandardExpense
    return cls(amount, description, category, expense_date, expense_id)
```

#### Collaboration during a real operation (adding an expense)

1. `MainWindow.on_add_clicked()` runs when the button is clicked.
2. It calls `create_expense()` with the text from the form fields → a `StandardExpense` or `BillExpense` is constructed and validated.
3. `ExpenseRepository.add(expense)` reads the object's properties and runs a parameterized `INSERT`.
4. The window clears the form, calls `refresh_table()`, which calls `repository.search()`; that returns new `Expense` objects built by the factory from the database rows.
5. The table, total label, and pie chart are updated.

### 4.2 Encapsulation, Inheritance, and Polymorphism

#### Encapsulation

The attributes are stored with a double-underscore prefix (`self.__amount`), which Python name-mangles to `_Expense__amount`. The values are exposed only through read-only properties:

```python
@property
def amount(self):
    return self.__amount
```

Because no setter exists, `expense.amount = 5` raises `AttributeError` (verified by test M03). To change a record, the program creates a new validated object and calls `repository.update()`. `ExpenseRepository` likewise keeps `__db_path` and its connection helper private. Name mangling is a convention that discourages outside access, not a security boundary.

#### Inheritance

`StandardExpense` and `BillExpense` inherit all attributes, validation, and `to_row()` from `Expense`, and add no duplicate code:

```python
class StandardExpense(Expense):
    def get_details(self):
        return f"{self.date} | {self.description} | {self.category} | {self.amount:,.2f}"

class BillExpense(Expense):
    def get_details(self):
        return f"{self.date} | BILL: {self.description} | {self.amount:,.2f}"
```

*Honest scope note:* the two subclasses differ only in how they describe themselves. A fuller design could add bill-specific data such as a due date; that is not implemented.

#### Polymorphism and abstraction

`Expense` is an abstract class (`ABC`) with the abstract method `get_details()`, so `Expense(...)` itself cannot be created (test M01 confirms a `TypeError`). The GUI calls the same method on any expense without checking its type; each subclass answers differently. The delete confirmation dialog uses it:

```python
answer = QMessageBox.question(
    self, "Confirm delete",
    f"Delete this expense?\n\n{expense.get_details()}",
    ...
)
```

A *Bills* expense displays `BILL: Electric bill`, while a *Food* expense does not.

---

## 5. SQLite Database Design

### 5.1 Tables and Relationships

#### Database file and relationship

**File:** `expenses.db` (created automatically by `ExpenseRepository.__init__`). **Tables:** `categories`, `expenses`.

```text
categories (1) ─────────── (many) expenses
  category_id (PK)               expense_id (PK)
  name (UNIQUE)                  category_id (FK -> categories.category_id)
```

The category names live in their own table so that an expense can only refer to a category that exists. The seven names are seeded from the `CATEGORIES` tuple in `expense_manager.py` (the Exam 2 list was updated for this version: *Education* was replaced by *Technology*, and *Health* was added).

#### Data dictionary

**`categories`**

| Column | Type | Constraints | Purpose |
|---|---|---|---|
| `category_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Category identifier |
| `name` | TEXT | NOT NULL, UNIQUE | Food, Transportation, Technology, Bills, Entertainment, Health, Other |

**`expenses`**

| Column | Type | Constraints | Purpose |
|---|---|---|---|
| `expense_id` | INTEGER | PRIMARY KEY AUTOINCREMENT | Record identifier (used for update/delete) |
| `amount` | REAL | NOT NULL, CHECK (amount > 0) | Amount spent |
| `description` | TEXT | NOT NULL, CHECK (length(trim(description)) > 0) | What the money was spent on |
| `category_id` | INTEGER | NOT NULL, FOREIGN KEY → `categories` | Category |
| `expense_date` | TEXT | NOT NULL | Date in `YYYY-MM-DD` (sorts correctly as text) |

#### Schema (actual `CREATE TABLE` statements from `database.py`)

```sql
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
```

The constraints are a second line of defence: Python validates first, and SQLite still rejects bad rows if code ever bypasses validation (tests R09, R10).

### 5.2 CRUD Operations and Transactions

#### Connection management, `commit()` and `rollback()`

Every repository method opens a short-lived connection through one private context manager:

```python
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
```

- `PRAGMA foreign_keys = ON` is required on **every** connection; SQLite does not enforce foreign keys otherwise.
- `commit()` runs only if the `with` block finishes without an exception; `rollback()` runs otherwise, so a failed operation leaves no partial data.
- `finally: conn.close()` guarantees the connection is released (see the debugging story in Section 8.4).

#### CRUD operations (parameterized SQL)

All values are passed as `?` parameters, never joined into the SQL string, which prevents SQL injection.

**Create** — `ExpenseRepository.add()`

```python
cur = conn.execute(
    """INSERT INTO expenses(amount, description, category_id, expense_date)
       VALUES (?, ?, (SELECT category_id FROM categories WHERE name = ?), ?)""",
    (expense.amount, expense.description, expense.category, expense.date),
)
return cur.lastrowid
```

**Read / Search** — `ExpenseRepository.search()` adds only the filters the user used:

```python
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
```

`SELECT_BASE` joins `expenses` to `categories` to get the category name. The characters `%` and `_` typed by the user are escaped so they are searched literally (test R06).

**Update** — `ExpenseRepository.update()`

```python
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
```

**Delete** — `ExpenseRepository.delete()`

```python
cur = conn.execute("DELETE FROM expenses WHERE expense_id = ?", (expense_id,))
if cur.rowcount == 0:
    raise DatabaseError("That expense no longer exists.")
```

**Multi-row transaction** — `import_many()` inserts all imported records with one `executemany()` inside one connection block, so either every record is saved or none (test R11).

#### Database error handling

Each method catches `sqlite3.Error` and re-raises it as `DatabaseError` with a plain-language message (for example, "Could not save the expense: …"). `MainWindow` catches `DatabaseError` and shows it in a message box, so a database fault does not crash the program.

---

## 6. PyQt6 GUI Design and Integration

### 6.1 Screen

The application has one main window (`MainWindow`) with two tabs.

| Tab | Purpose |
|---|---|
| **Expenses** | Entry form, search/filter bar, record table, delete/import buttons, total label |
| **Pie Chart** | Pie chart and legend of spending per category for the currently shown records |

![Empty application window](screenshots/01_empty_app.png)

*Figure 1 – Main window on first run.* 

![Window with records](screenshots/02_with_records.png)

*Figure 2 – Expenses tab with seven records.* 

### 6.2 Controls

| Control | Widget | Purpose |
|---|---|---|
| Amount, Description, Date | `QLineEdit` | Text input. The date field defaults to today. |
| Category | `QComboBox` | Choose from the seven categories (prevents invalid categories in the form). |
| Add Expense / Update Selected / Clear Form | `QPushButton` | Create, update, and reset the form. Update is enabled only when a row is selected. |
| Search box | `QLineEdit` | Filters by description as the user types. |
| Category filter | `QComboBox` | "All categories" or one category. |
| From / To | `QLineEdit` | Date range filter in `YYYY-MM-DD`. |
| Reset Filters | `QPushButton` | Clears all filters. |
| Record table | `QTableWidget` | Read-only, whole-row, single selection. |
| Delete Selected | `QPushButton` | Deletes the selected record after confirmation. Enabled only when a row is selected. |
| Import from JSON… | `QPushButton` + `QFileDialog` | Imports an Exam 2 `expenses.json`. |
| Total label / status bar | `QLabel`, `QStatusBar` | Shows record count, total, and feedback messages. |
| Message boxes | `QMessageBox` | Validation errors, database errors, delete confirmation. |
| Pie chart | custom `QWidget` | Drawn with `QPainter`. |

Layout is built with `QVBoxLayout`, `QHBoxLayout`, and `QFormLayout`, grouped with `QGroupBox`, inside a `QTabWidget`.

### 6.3 Signals and Slots

```python
self.add_button.clicked.connect(self.on_add_clicked)
self.update_button.clicked.connect(self.on_update_clicked)
self.delete_button.clicked.connect(self.on_delete_clicked)
self.import_button.clicked.connect(self.on_import_clicked)
self.reset_button.clicked.connect(self.on_reset_filters)
self.table.itemSelectionChanged.connect(self.on_selection_changed)
self.search_input.textChanged.connect(self.refresh_table)
self.filter_category.currentIndexChanged.connect(self.refresh_table)
self.from_input.editingFinished.connect(self.refresh_table)
self.to_input.editingFinished.connect(self.refresh_table)
```

| Signal | Slot (event handler) | Effect |
|---|---|---|
| `clicked` (Add) | `on_add_clicked` | Validate → insert → refresh |
| `clicked` (Update) | `on_update_clicked` | Validate → update → refresh |
| `clicked` (Delete) | `on_delete_clicked` | Confirm → delete → refresh |
| `itemSelectionChanged` | `on_selection_changed` | Copies the selected record into the form; enables Update/Delete |
| `textChanged` / `currentIndexChanged` / `editingFinished` | `refresh_table` | Re-runs the search and redraws table, total, and chart |

### 6.4 Input Validation and Feedback

Validation is not duplicated in the GUI. The handlers call `create_expense()`, whose constructor uses the Exam 2 validators. A `ValueError` is caught and displayed:

```python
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
```

| Invalid input | Message shown |
|---|---|
| Non-numeric amount (`abc`) | "Amount must be a number (example: 150 or 49.50)." |
| Zero or negative amount | "Amount must be greater than zero." |
| Blank description | "Description cannot be blank." |
| Impossible/badly formatted date | "Date must be a real date in YYYY-MM-DD format." |
| Invalid filter date | Status-bar text: "Filter dates must be real dates in YYYY-MM-DD format." (table keeps its previous content) |

![Search result](screenshots/03_search.png)

*Figure 3 – Searching "din" shows only matching records.* 

![Row selected for editing](screenshots/04_row_selected_for_edit.png)

*Figure 4 – A selected row loaded into the form for update. The status bar shows the earlier validation error from the invalid-amount check.* 

### 6.5 The Pie Chart

`PieChartWidget` receives a dictionary `{category: total}` from `MainWindow.refresh_table()` via `set_data()`, which calls `update()`; Qt then calls `paintEvent()`. Each category's slice angle is its share of the total, drawn with `painter.drawPie()`, and a legend lists the amount and percentage.

```python
span = int(round(-value / total * 360 * 16))   # clockwise
painter.drawPie(pie, start, span)
start += span
```

Because the chart is fed the *currently displayed* records, filtering by date or category also changes the chart (test G06). If there are no records the widget shows "No expenses to chart."

![Pie chart](screenshots/05_pie_chart.png)

*Figure 5 – Pie chart tab.* 

### 6.6 Flow of a User Action

```text
User action  ->  PyQt signal  ->  slot (MainWindow)  ->  models.create_expense()
   ->  ExpenseRepository (SQL)  ->  SQLite  ->  refresh_table()  ->  table / total / chart / status bar
```

---

## 7. Implemented Functions

### 7.1 Major Functions

| Function | Layer | Responsibility |
|---|---|---|
| `parse_amount()`, `validate_date()` | Exam 2 module | Convert/validate raw text input |
| `create_expense()`, `Expense.__init__()` | Model | Build a validated expense object |
| `ExpenseRepository.add / search / get / update / delete` | Database | CRUD |
| `ExpenseRepository.total / summary_by_category` | Database | Totals and per-category sums |
| `ExpenseRepository.import_many()` | Database | Atomic multi-record insert |
| `MainWindow.on_add_clicked / on_update_clicked / on_delete_clicked` | GUI | Event handlers |
| `MainWindow.refresh_table()` | GUI | Re-query and redraw table, total, chart |
| `MainWindow.import_json()` | GUI | Load an Exam 2 JSON file into SQLite |
| `PieChartWidget.paintEvent()` | GUI | Draw the chart |

### 7.2 Numbered Workflow: Deleting an Expense (complete transaction)

1. The user types "din" in the search box → `textChanged` → `refresh_table()` shows only matching rows.
2. The user clicks a row → `itemSelectionChanged` → `on_selection_changed()` enables **Delete Selected** and fills the form.
3. The user clicks **Delete Selected** → `on_delete_clicked()`.
4. The handler finds the `Expense` object for that row in `visible_expenses` and opens a confirmation box showing `expense.get_details()`.
5. If the user chooses **No**, the status bar shows "Delete cancelled." and nothing changes.
6. If the user chooses **Yes**, `repository.delete(expense.id)` runs `DELETE … WHERE expense_id = ?` inside `__connect()`, which commits.
7. If SQLite fails, `DatabaseError` is shown in a message box and the table is unchanged.
8. On success, the status bar shows "Expense deleted.", the form is cleared, and `refresh_table()` redraws the table, total label, and pie chart.

The **add** workflow is described in Section 4.1 (*Collaboration during a real operation*); **update** follows the same pattern as add, using the selected record's `expense_id`.

### 7.3 Error Presentation

All errors reach the user through `MainWindow.__error()`, which shows a `QMessageBox.warning` and repeats the message in the status bar. File-import errors (damaged JSON, wrong structure) use the same path and import nothing.

---

## 8. Testing, Debugging, and Results

### 8.1 Test Environment

| Item | Value |
|---|---|
| Python version | Python 3.14.9 |
| PyQt6 version | PyQt 6.12.1 |
| Operating system | CachyOS Linux |
| Test date | December 6, 2026 |
| Command | `python -m unittest test_app test_expense_manager -v` |

The automated GUI tests use Qt's `offscreen` platform (set inside `test_app.py`), so they need no visible window. They simulate button clicks and text entry on the real `MainWindow`, replace message boxes with mock objects, and use a temporary database for each test.

### 8.2 Test Cases


| Test ID | Feature | Input / precondition | Expected result | Observed actual result | Status |
|---|---|---|---|---|---|
| G01 | Add expense (GUI) | Amount `150`, description `Lunch`, click Add | Row saved; table shows 1 row; total contains `150.00` | 1 record in database, 1 table row, label showed `150.00` | Pass |
| G02 | Invalid amount (GUI) | Amount `abc`, click Add | Warning box shown; nothing saved | Warning shown once; record count remained 0 | Pass |
| G03 | Delete with confirmation | Select row, choose No, then Yes | No → record kept; Yes → record and table row removed | After No: 1 record; after Yes: 0 records, 0 table rows | Pass |
| G04 | Search | 3 records; search `lunch`; then Reset | 2 matches, then all 3 | Table showed 2 rows, then 3 after reset | Pass |
| G05 | Update | Select row, change description, click Update | Database row changes | Description became `Late lunch` | Pass |
| G06 | Pie chart follows filter | Food 100 + Technology 300; filter Food | Chart data `{Food:100, Technology:300}`, then `{Food:100}` | Matched in both states | Pass |
| R06 | Wildcard / injection safety | Search `%` and `'; DROP TABLE expenses;--` | `%` matches only the record containing `%`; table not dropped | 1 match for `%`; 0 for injection text; count still 2 | Pass |
| R09 | CHECK constraint | Direct SQL insert with amount `-5` | `IntegrityError` | `IntegrityError` raised | Pass |
| R10 | Foreign key | Direct SQL insert with `category_id` 999 | `IntegrityError` | `IntegrityError` raised | Pass |
| R11 | Import rollback | Import list where 2nd record fails | `DatabaseError`; no partial rows | Error raised; count 0 | Pass |
| G08 | Damaged JSON import | File contains `{ not json` | Rejected with message; nothing imported | Warning shown; count 0 | Pass |
| R08 | Persistence | Add, then create a new repository on the same file | Data still present | Count 1 after reopening | Pass |
| M01 | Abstract class | `Expense(...)` | `TypeError` | `TypeError` raised | Pass |
| M03 | Encapsulation | `expense.amount = 5` | `AttributeError` | `AttributeError` raised | Pass |

The remaining automated tests (R01–R05, R07, R12, M02, M04, G07 and the 14 Exam 2 tests) also passed. The command output is the supporting evidence:

![Test run output](screenshots/06_test_run.png)


| Test ID | Scenario | Expected | Your actual result | Status |
|---|---|---|---|---|
| MT1 | Close and reopen the app after adding records | Records still listed | Records remained listed after closing and reopening the app. | Pass |
| MT2 | Type an impossible date `2026-02-30` in the form | Date error message box | Date error message box appeared; invalid date was rejected. | Pass |
| MT3 | Enter `2026-13-01` in the From filter | Status-bar message; table unchanged | Status-bar validation message appeared; table contents stayed unchanged. | Pass |
| MT4 | Click the Pie Chart tab with no records | "No expenses to chart." | Pie chart displayed "No expenses to chart." | Pass |

### 8.3 Boundary and Invalid Cases Covered

Zero/negative/non-numeric amounts, blank descriptions, invalid categories and dates, empty database (chart and totals), duplicate-safe searching (`%`, `_`, SQL text), missing-row delete, damaged JSON, and failed batch import are all covered by the Exam 2 tests plus tests M04, R04, R06, R11 and G08.

### 8.4 Debugging Investigation

**Observation.** The first full run of the new test suite passed, but the output was flooded with warnings of this form: `ResourceWarning: unclosed database in <sqlite3.Connection object …>`.

**What I checked.**
1. I read `database.py` and found that `__connect()` returned a plain `sqlite3.connect()` connection used as `with self.__connect() as conn:`.
2. I confirmed in the `sqlite3` documentation that using a connection in a `with` statement commits or rolls back, but **does not close** it.
3. I connected this to the warning text: each repository call opened a connection that was never closed.

**Evidence.** The warnings appeared once per repository operation during the test run, which matches the cause above.

**Fix.** `__connect()` was rewritten as a `@contextmanager` that commits on success, rolls back on exception, and closes in a `finally` block (the code shown in Section 5.2).

**Retest.** I re-ran the test suite with `python -W error::ResourceWarning -m unittest test_app` to make resource leaks visible. The repository warnings were gone, and all 24 tests passed with no warnings. The remaining warnings came from the *tests themselves* (`test_R09` and `test_R10` opened their own connections with `with sqlite3.connect(...)`); those were changed to `with closing(sqlite3.connect(...))`. The final run completed cleanly:

![Test app](screenshots/07_test_app.png)

---

## 9. Conclusion and Limitations

### 9.1 Conclusion

The project turned the Exam 2 console tracker into a desktop application that uses OOP, SQLite, and PyQt6 together. The model classes protect their data with encapsulation, share validation through inheritance, and describe themselves through polymorphic `get_details()`. SQLite stores the data with primary/foreign keys and constraints, and all CRUD operations are implemented through one repository class with transactions. The GUI connects user actions to the repository through signals and slots and gives clear feedback. The requested features — **delete, search/filter, and a pie chart** — plus **update** and **JSON import** are implemented and covered by automated tests.

### 9.2 Limitations (accurate to the current code)

- **Floating-point money:** amounts are stored as `REAL`. For this scale it is acceptable, but production accounting should use integer cents.
- **Duplicate imports:** importing the same `expenses.json` twice inserts the records twice; there is no duplicate detection.
- **Single user:** a new connection is opened per operation and there is no locking strategy for several programs writing at once.
- **Typed dates:** dates are typed text, not a calendar picker. Filter dates are checked when the field loses focus.
- **GUI testing:** automated GUI tests run in Qt's offscreen mode and simulate clicks; they do not replace manual testing on a real display.
- **Fixed categories:** the seven categories are set in `CATEGORIES` and cannot be added or removed in the GUI. Old Exam 2 JSON files that use the removed *Education* category are rejected by the import (all-or-nothing), because that name is no longer valid.
- **Subclass depth:** `BillExpense` differs from `StandardExpense` only in its description; no bill-specific fields exist yet.
- The Exam 2 console menu and its `.bak` damaged-file backup are not part of this GUI version.

### 9.3 Future Enhancements (**not implemented**)

1. Export to CSV or Excel.
2. Monthly and yearly reports.
3. Calendar date picker and sortable table columns.
4. Bill-specific fields (due date, paid/unpaid).
5. Integer-cents money storage and duplicate detection on import.

---

## 10. References

- Python Software Foundation. *Python 3 Documentation*. https://docs.python.org/3/
- Python Software Foundation. *sqlite3 — DB-API 2.0 interface for SQLite databases*. https://docs.python.org/3/library/sqlite3.html
- Python Software Foundation. *unittest — Unit testing framework*. https://docs.python.org/3/library/unittest.html
- Python Software Foundation. *abc — Abstract Base Classes*. https://docs.python.org/3/library/abc.html
- Python Software Foundation. *json — JSON encoder and decoder*. https://docs.python.org/3/library/json.html
- Riverbank Computing. *PyQt6 Documentation*. https://www.riverbankcomputing.com/static/Docs/PyQt6/
- The Qt Company. *Qt for Python / Qt Widgets documentation* (QPainter, QTableWidget, signals and slots). https://doc.qt.io/qtforpython-6/
- SQLite. *SQLite Foreign Key Support*. https://www.sqlite.org/foreignkeys.html
