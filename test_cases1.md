# Personal Expense Tracker – Functional Test Cases

**All 38 automated unit tests passed (`python -m unittest test_app test_expense_manager -v`; run again on 2026-12-13 with Python 3.13, Qt offscreen mode).** GUI results marked "(script)" come from a script that clicks the real PyQt6 `MainWindow` using a temporary database; they were not clicked by hand. Manual results in Section D were recorded by the author on 2026-12-06 (Python 3.14.9, PyQt 6.12.1, CachyOS Linux), as written in the README.
To repeat the automated tests run `python -m unittest test_app test_expense_manager -v` in the project folder; for manual cases use the GUI (`python main.py`).

Types: **N** = normal, **B** = boundary, **I** = invalid input.

Categories in the app: Food, Transportation, Technology, Bills, Entertainment, Health, Other.

## A. Automated tests – expense logic and JSON handling (`test_expense_manager.py`)

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| EXP_001 | N | Add a valid expense | Empty list | `add_expense(list, 150, "USB cable", "Technology", "2026-11-13")` | One record with amount 150 and category Technology | Passed in unittest run (`test_T01_add_valid_expense`) | Pass |
| EXP_002 | N | Total of two expenses | Empty list | Add 150 and 50, call `calculate_total` | 200 | Passed in unittest run (`test_T02_calculate_total`) | Pass |
| EXP_NEG_001 | I | Negative amount | Empty list | `add_expense(list, -100, …)` | `ValueError`; list stays empty | Passed in unittest run (`test_T03_negative_amount_rejected`) | Pass |
| EXP_NEG_002 | I | Non-numeric amount | – | `parse_amount("abc")` | `ValueError`, no crash | Passed in unittest run (`test_T04_non_numeric_amount`) | Pass |
| EXP_003 | N | Summary by category | Empty list | Add Food 100 + 50 and Technology 200; `summarize_by_category` | Food 150, Technology 200 | Passed in unittest run (`test_T06_summarize_by_category`) | Pass |
| EXP_B_001 | B | Smallest valid amount | – | `parse_amount("0.01")` and `parse_amount("0")` | 0.01 accepted; 0 raises `ValueError` | Passed in unittest run (`test_T07_boundary_amount`) | Pass |
| EXP_NEG_003 | I | Blank description | Empty list | `add_expense(list, 20, "   ", …)` | `ValueError`; list stays empty | Passed in unittest run (`test_T08_blank_description`) | Pass |
| EXP_NEG_004 | I | Impossible and badly formatted dates | – | `validate_date("2026-02-30")`; `validate_date("13/11/2026")`; `validate_date("2026-02-28")` | First two raise `ValueError`; last returns the date | Passed in unittest run (`test_T09_invalid_date`) | Pass |
| EXP_NEG_005 | I | Category not in the list | Empty list | `add_expense(list, 20, "Gym", "Fitness", …)` | `ValueError`; list stays empty | Passed in unittest run (`test_T10_invalid_category`) | Pass |
| EXP_B_002 | B | Totals with no expenses | – | `calculate_total([])`; `summarize_by_category([])` | 0 and `{}` | Passed in unittest run (`test_T13_empty_list_totals`) | Pass |
| EXP_004 | N | Rows for display | One expense added | `view_expenses(list)` | `[(date, description, category, amount)]` | Passed in unittest run (`test_T14_view_expenses_rows`) | Pass |
| FIL_001 | N | Save then load JSON | Two expenses | `save_expenses` to a temp file, then `load_expenses` | Loaded list equals saved list | Passed in unittest run (`test_T11_save_and_load_round_trip`) | Pass |
| FIL_B_001 | B | Load a missing JSON file | File does not exist | `load_expenses(path)` | Empty list | Passed in unittest run (`test_T05_load_missing_file`) | Pass |
| FIL_NEG_001 | I | Load a damaged JSON file | File contains `{ this is not valid json` | `load_expenses(path)` | `ValueError`, not wrong data | Passed in unittest run (`test_T12_damaged_file`) | Pass |

## B. Automated tests – classes, database and GUI (`test_app.py`)

Each test uses its own temporary database file. GUI tests (AGUI) simulate button clicks and typing on the real `MainWindow` and replace message boxes with mock objects.

### B1. Classes (`models.py`)

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| CLS_NEG_001 | I | Abstract base class | – | `Expense(10, "x", "Food", "2026-11-13")` | `TypeError` | Passed in unittest run (`test_M01_abstract_base_cannot_be_created`) | Pass |
| CLS_001 | N | Factory and polymorphism | – | `create_expense` for a Food and a Bills expense; `get_details()` on both | Food → `StandardExpense`; Bills → `BillExpense`; Bills text contains `BILL` and the two texts differ | Passed in unittest run (`test_M02_factory_and_polymorphism`) | Pass |
| CLS_NEG_002 | I | Read-only properties | An expense object exists | `expense.amount = 5` | `AttributeError` | Passed in unittest run (`test_M03_encapsulation_properties_read_only`) | Pass |
| CLS_NEG_003 | I | Invalid values are rejected by the constructor | – | Amount 0; blank description; category `Fitness`; date `2026-02-30` | `ValueError` for each | Passed in unittest run (`test_M04_invalid_values_rejected`) | Pass |

### B2. Database (`database.py`)

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| DB_001 | N | Create and read | Empty database | `add` a Technology expense; `get(id)` | Same description, amount and category returned | Passed in unittest run (`test_R01_add_and_read`) | Pass |
| DB_002 | N | Update | One record | `update(id, new_expense)` | Description, amount and date changed | Passed in unittest run (`test_R02_update`) | Pass |
| DB_003 | N | Delete | One record | `delete(id)`; `get(id)`; `count()` | `None` and count 0 | Passed in unittest run (`test_R03_delete`) | Pass |
| DB_NEG_001 | I | Delete a record that does not exist | – | `delete(9999)` | `DatabaseError` | Passed in unittest run (`test_R04_delete_missing_raises`) | Pass |
| DB_004 | N | Search by text, category and dates | Three records | Search `lunch` (lower case); category Food; `date_from`; `date_to`; `zzz` | 1, 2, 2, 1 and 0 matches | Passed in unittest run (`test_R05_search_text_category_dates`) | Pass |
| DB_NEG_002 | I | Wildcards and SQL text are searched literally | Records `100% cotton` and `Plain` | Search `%`; search `'; DROP TABLE expenses;--` | 1 match; 0 matches; table not dropped (count still 2) | Passed in unittest run (`test_R06_search_wildcards_and_injection_are_literal`) | Pass |
| DB_005 | N | Total and category summary | Food 100 + 50, Technology 200 | `summary_by_category()`; `total()` | `{Food: 150, Technology: 200}`; 350 | Passed in unittest run (`test_R07_summary_and_total`) | Pass |
| DB_006 | N | Data survives reopening | One record saved | Create a second `ExpenseRepository` on the same file | `count()` is 1 | Passed in unittest run (`test_R08_data_persists_after_reopen`) | Pass |
| DB_NEG_003 | I | CHECK constraint | – | Direct SQL insert with amount `-5` | `sqlite3.IntegrityError` | Passed in unittest run (`test_R09_check_constraint_blocks_bad_row`) | Pass |
| DB_NEG_004 | I | Foreign key | – | Direct SQL insert with `category_id` 999 | `sqlite3.IntegrityError` | Passed in unittest run (`test_R10_foreign_key_enforced`) | Pass |
| DB_NEG_005 | I | Import fails half-way | Empty database | `import_many([good, bad])` | `DatabaseError`; nothing saved (count 0) | Passed in unittest run (`test_R11_import_many_rolls_back_on_failure`) | Pass |
| DB_007 | N | All seven categories work | Empty database | Save one expense per category; `summary_by_category()` | Seven totals, one per category, and the `CATEGORIES` tuple has the seven expected names | Passed in unittest run (`test_R12_every_category_can_be_saved_and_summarized`) | Pass |

### B3. GUI simulated by unittest (`gui.py`)

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| AGUI_001 | N | Add through the button | Empty database | Amount `150`, description `Lunch`, click Add | 1 database record, 1 table row, total label shows `150.00` | Passed in unittest run (`test_G01_add_via_button_updates_table_and_total`) | Pass |
| AGUI_NEG_001 | I | Invalid amount | Empty database | Amount `abc`, click Add | Warning shown once; nothing saved | Passed in unittest run (`test_G02_invalid_amount_shows_error_and_saves_nothing`) | Pass |
| AGUI_002 | N | Delete asks for confirmation | One record, row selected | Click Delete → No; click Delete → Yes | No keeps the record; Yes removes it and the table row | Passed in unittest run (`test_G03_delete_asks_confirmation`) | Pass |
| AGUI_003 | N | Search box and Reset | Three records | Type `lunch`; click Reset Filters | 2 rows, then 3 rows | Passed in unittest run (`test_G04_search_box_filters_table`) | Pass |
| AGUI_004 | N | Update the selected row | One record | Select row, change description, click Update | Database description is `Late lunch` | Passed in unittest run (`test_G05_update_selected`) | Pass |
| AGUI_005 | N | Chart follows the filter | Food 100 and Technology 300 | Read chart data; filter Food | `{Food: 100, Technology: 300}`, then `{Food: 100}` | Passed in unittest run (`test_G06_pie_chart_data_follows_filter`) | Pass |
| AGUI_006 | N | Import a valid JSON file | Empty database | `import_json(file with 1 record)` | 1 record imported | Passed in unittest run (`test_G07_import_json`) | Pass |
| AGUI_NEG_002 | I | Import a damaged JSON file | Empty database | `import_json(file containing "{ not json")` | Returns 0; warning shown; nothing saved | Passed in unittest run (`test_G08_import_damaged_json_rejected`) | Pass |

## C. GUI script tests (real `MainWindow`, temporary database)

Script run on 2026-12-13 with Python 3.13 and Qt offscreen mode. Message boxes were replaced with mock objects so the text they would show could be recorded.

### C1. Start-up and adding expenses

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| GUI_001 | N | First start | New empty database | Open the window | Title "Personal Expense Tracker"; tabs Expenses and Pie Chart; empty table; Update and Delete disabled; status "Ready"; date field is today | Script test (2026-12-13): all as expected; label "Showing 0 record(s) \| Total: 0.00" | Pass (script) |
| GUI_002 | N | Category lists | App open | Read the form and filter drop-downs | Form lists the seven categories; filter starts with "All categories" | Script test (2026-12-13): Food, Transportation, Technology, Bills, Entertainment, Health, Other; filter shows "All categories" | Pass (script) |
| GUI_003 | N | Add a valid expense | App open | Amount `150`, description `Lunch`, Food, date 2026-11-13 → Add Expense | Row appears; status "Expense recorded and saved."; form cleared; total updates | Script test (2026-12-13): row `2026-11-13 / Lunch / Food / 150.00`; status as expected; fields cleared; "Showing 1 record(s) \| Total: 150.00" | Pass (script) |
| GUI_NEG_001 | I | Amount is text | App open | Amount `abc` → Add | Warning "Amount must be a number…"; nothing saved | Script test (2026-12-13): "Amount must be a number (example: 150 or 49.50)."; record count unchanged | Pass (script) |
| GUI_NEG_002 | I | Amount is zero or negative | App open | Amount `0`, then `-5` → Add | Warning "Amount must be greater than zero." each time | Script test (2026-12-13): "Amount must be greater than zero." for both; record count unchanged | Pass (script) |
| GUI_NEG_003 | I | Amount is `nan` | App open | Amount `nan` → Add | Rejected as not a number | Script test (2026-12-13): "Amount must be a number (example: 150 or 49.50)." | Pass (script) |
| GUI_NEG_004 | I | Blank description | App open | Amount `10`, description of three spaces → Add | Warning "Description cannot be blank." | Script test (2026-12-13): "Description cannot be blank."; record count unchanged | Pass (script) |
| GUI_NEG_005 | I | Impossible or badly written date | App open | Dates `2026-02-30`, `13/11/2026`, `2026-1-5` → Add | Warning "Date must be a real date in YYYY-MM-DD format." each time | Script test (2026-12-13): that message for all three; record count unchanged | Pass (script) |
| GUI_B_001 | B | Smallest valid amount | App open | Amount `0.01` → Add | Accepted | Script test (2026-12-13): saved as 0.01; "Expense recorded and saved." | Pass (script) |
| GUI_B_002 | B | More than two decimals | App open | Amount `1.239` → Add | Rounded to two decimals | Script test (2026-12-13): saved as 1.24 | Pass (script) |
| GUI_B_003 | B | Very large amount | App open | Amount `1000000` → Add | Accepted; shown with thousands separators | Script test (2026-12-13): table shows `1,000,000.00` | Pass (script) |
| GUI_B_004 | B | Spaces around description | App open | Description `  padded  ` → Add | Stored without the extra spaces | Script test (2026-12-13): stored as `padded` | Pass (script) |
| GUI_B_005 | B | Very long description | App open | Description of 200 characters → Add | Accepted (no maximum length is set in the program) | Script test (2026-12-13): all 200 characters stored. No limit is enforced; see Section E | Pass (script) |

### C2. Update and delete

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| GUI_004 | N | Select a row | Dinner (Food, 85.50, 2026-11-17) exists | Search `Dinner` → click the row | Form shows the record; Update and Delete become enabled | Script test (2026-12-13): form showed 85.50 / Dinner / Food / 2026-11-17; both buttons enabled | Pass (script) |
| GUI_005 | N | Update a record | Dinner selected | Change amount to `95` → Update Selected | Table shows 95.00; status "Expense updated." | Script test (2026-12-13): row `Dinner / Food / 95.00`; status "Expense updated." | Pass (script) |
| GUI_NEG_006 | I | Update with an invalid amount | Dinner selected | Amount `abc` → Update Selected | Warning; record unchanged | Script test (2026-12-13): "Amount must be a number (example: 150 or 49.50)."; amount still 95.0 in the database | Pass (script) |
| GUI_006 | N | Delete – cancel | Electric bill (Bills, 1,800.00) selected | Delete Selected → No | Record kept; status "Delete cancelled."; dialog text uses the Bills description | Script test (2026-12-13): count unchanged; "Delete cancelled."; dialog text "Delete this expense? 2026-11-15 \| BILL: Electric bill \| 1,800.00" | Pass (script) |
| GUI_007 | N | Delete – confirm | Same row selected | Delete Selected → Yes | Record removed; status "Expense deleted." | Script test (2026-12-13): count reduced by 1; status "Expense deleted."; search for `Electric` now shows no rows | Pass (script) |

### C3. Search and filter

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| GUI_008 | N | Search by description | Several records, one is Dinner | Type `din` | Only Dinner shown | Script test (2026-12-13): `2026-11-17 / Dinner / Food / 95.00` | Pass (script) |
| GUI_009 | N | Search ignores capitals | Same | Type `DIN` | Same single match | Script test (2026-12-13): 1 row shown | Pass (script) |
| GUI_NEG_007 | I | Search with no match | Several records | Type `zzzz` | Empty table; total 0.00 | Script test (2026-12-13): 0 rows; "Showing 0 record(s) \| Total: 0.00" | Pass (script) |
| GUI_010 | N | Filter by category | Four Food records | Choose Food | Only Food rows; total of those rows | Script test (2026-12-13): 4 rows; "Showing 4 record(s) \| Total: 246.25" | Pass (script) |
| GUI_011 | N | Search and category together | Same | Type `o` and choose Food | Only Food rows whose description contains `o` | Script test (2026-12-13): only `Round` | Pass (script) |
| GUI_012 | N | Date range | Records from 2026-11-13 to 2026-11-18 | From `2026-11-16`; then To `2026-11-16` | From only: all records on or after that date; with To: only that day | Script test (2026-12-13): 4 rows, then 2 rows both dated 2026-11-16 | Pass (script) |
| GUI_NEG_008 | I | Filter with an invalid date | Table showing records | From `2026-13-01` | Status message; table unchanged | Script test (2026-12-13): status "Filter dates must be real dates in YYYY-MM-DD format."; table contents unchanged | Pass (script) |
| GUI_013 | N | Reset Filters | Filters active | Click Reset Filters | All filters cleared; all records shown | Script test (2026-12-13): search, From and To empty; "All categories"; 7 rows | Pass (script) |

### C4. Pie chart

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| GUI_014 | N | Chart data matches the records | Technology, Food, Health and Entertainment records | Read the chart data | One total per category | Script test (2026-12-13): Technology 999.99, Food 246.25, Health 240.0, Entertainment 300.0 | Pass (script) |
| GUI_015 | N | Chart tab note | Same | Open the Pie Chart tab | Note states how many records the chart covers | Script test (2026-12-13): tab index 1; "Chart covers the 7 record(s) currently shown (search/filter applies)." | Pass (script) |
| GUI_B_006 | B | Chart with no records | Empty database | Read the chart data | Empty data; widget shows "No expenses to chart." | Script test (2026-12-13): chart data empty and note says 0 records. The words drawn on the widget were not read by the script; see manual test MT4 | Pass (script) |

### C5. Import and persistence

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| GUI_016 | N | Import a valid JSON file | File with one Technology record | `import_json(file)` | 1 record added; status "Imported 1 expense(s)." | Script test (2026-12-13): returned 1; count increased by 1; status as expected | Pass (script) |
| GUI_NEG_009 | I | Import a damaged file | File contains `{ nope` | `import_json(file)` | Message; nothing imported | Script test (2026-12-13): "The data file is not valid JSON (it may be damaged)."; count unchanged | Pass (script) |
| GUI_NEG_010 | I | Import an old file with the removed category | File has a Food record and an `Education` record | `import_json(file)` | Whole import rejected; nothing saved (all-or-nothing) | Script test (2026-12-13): "Please select a valid category."; count unchanged, even the valid Food record was not added | Pass (script) |
| DB_008 | N | Data persists | 8 records saved | Open a new window on the same database file | Same 8 records shown | Script test (2026-12-13): 8 records in the database and 8 table rows | Pass (script) |

## D. Manual GUI tests (author)

Recorded by the author on 2026-12-06 (Python 3.14.9, PyQt 6.12.1, CachyOS Linux), as written in the README.

| ID | Type | Scenario | Precondition | Steps | Expected result | Actual result | Status |
|---|---|---|---|---|---|---|---|
| MT1 | N | Data persists after closing | Records added | Close the app and open it again | Records still listed | Records remained listed after closing and reopening the app. | Pass |
| MT2 | I | Impossible date in the form | App open | Type `2026-02-30` in the date field → Add | Date error message box | Date error message box appeared; invalid date was rejected. | Pass |
| MT3 | I | Invalid date in the From filter | Records shown | Enter `2026-13-01` in From | Status-bar message; table unchanged | Status-bar validation message appeared; table contents stayed unchanged. | Pass |
| MT4 | B | Pie chart with no records | Empty database | Click the Pie Chart tab | "No expenses to chart." | Pie chart displayed "No expenses to chart." | Pass |

## E. Observations and limits of these tests

- **No maximum description length:** a 200-character description is accepted (GUI_B_005). The table column stretches, but no limit exists in the program or the database.
- **Chart appearance:** the script tests check the data that is given to the chart, not the pixels. How the chart looks was checked with the screenshot in the README (Figure 5) and manual test MT4.
- **Script tests are not hand-clicked:** they call the real handlers through the buttons and input boxes, but a person using a real display may notice layout or focus problems that a script cannot.
- **Old JSON files:** records using the removed *Education* category are rejected on import (GUI_NEG_010); they must be changed to a current category first.
