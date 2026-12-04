# Expense Tracker

A small personal expense tracker: add, list, edit, delete, filter, and see a monthly summary.
Python 3 standard library + SQLite + one static HTML page. **No dependencies, no build step.**

## How to run

Requires Python 3.8+ (nothing else to install).

```bash
cd expense-tracker
python app.py        # use python3 on Mac/Linux
```

Open **http://127.0.0.1:8000**. Stop with Ctrl+C. Data is saved in `expenses.db` (created on first run) and survives restarts.

Optional environment variables:

| Variable   | Default         | Purpose                                         |
|------------|-----------------|-------------------------------------------------|
| `PORT`     | `8000`          | Port to listen on                               |
| `CURRENCY` | `INR`           | ISO currency code used for display (e.g. `USD`) |
| `DB_PATH`  | `./expenses.db` | SQLite file location                            |

Example (PowerShell): `$env:PORT=9000; python app.py`. Example (Mac/Linux): `CURRENCY=USD PORT=9000 python3 app.py`.

Run the tests (optional, stdlib `unittest`, uses a temporary database):

```bash
python -m unittest discover -s tests -v
```

## Features

1. **Add expense**: title, amount, category (Food / Transport / Shopping / Bills / Entertainment / Other), date (defaults to today), optional note.
2. **List**: all expenses, newest date first (ties: newest entry first), every field shown, with the count and total of what is currently shown.
3. **Edit / delete**: Edit loads the expense into the form; Delete asks for confirmation inline.
4. **Monthly summary**: total and per-category breakdown (amount and share) for the current month. A month picker lets you look at other months (bonus). It never changes with the list filters.
5. **Filters**: category, from/to date (inclusive) and partial title match. They combine (AND) and apply live. Title search ignores case and accents ("cafe" finds "Café").

## Verify (about 2 minutes)

1. Add several expenses with different dates and categories. Leave the note empty on one, and confirm the date starts as today. The list shows every field, newest date first.
2. Edit an expense and save it, then delete another (use the inline "Yes, delete"). Reload the page and confirm the changes persist.
3. Add an expense dated in a different month. The summary counts only the selected month (current by default) and does not change when you use the filters. Use the month picker to see the other month.
4. Filter by category, by from/to dates, and by part of a title, alone and together. The line above the list shows the count and total of the filtered rows. Search for text that matches nothing to see the empty state.
5. Try a blank title, an amount of 0 or -5, an amount like 1.234, and a From date later than the To date. Each is rejected with a message.

## Data flow

`static/index.html` calls the JSON API with `fetch`. `server.py` routes each request, `validation.py` checks the input, and `db.py` runs parameterized SQLite queries (rupees are converted to integer paise on the way in and back on the way out). After any change the page reloads the list and the monthly summary. The server re-validates everything; the browser checks are only for quick feedback.

## Project layout

```
app.py              entry point
config.py           settings (port, currency, DB path, categories)
validation.py       input validation and date/month parsing
db.py               SQLite schema, queries, accent-insensitive search, monthly summary
server.py           HTTP routing and JSON responses
static/index.html   frontend (HTML/CSS/JS)
tests/test_app.py   unit tests for validation, filters, search, summary
```

API: `GET/POST /api/expenses`, `PUT/DELETE /api/expenses/<id>`, `GET /api/summary[?month=YYYY-MM]`, `GET /api/config`.

## Stack choices and tradeoffs

- **Python standard library (`http.server`, `sqlite3`)**: runs on any machine with Python, nothing to install. Tradeoff: no web framework, so routing is hand-written, and `http.server` is not for production or heavy concurrency (fine for one local user).
- **SQLite**: real queries (filtering, sorting, `SUM`/`GROUP BY`) in a single file, no database server. Tradeoff: single user.
- **Plain HTML/CSS/JS in one file**: no toolchain. Tradeoff: manual DOM rendering instead of a framework. User text is inserted with `textContent`, so there is no HTML injection.
- **Money as integer minor units (paise)**: totals are exact, no float rounding.
- **Dates as ISO `YYYY-MM-DD` text**: sort and range-compare correctly.
- **Title search runs in Python** (after the SQL category/date filters) so accents and case are handled properly; SQLite's `LIKE` only handles ASCII case. Tradeoff: fine for thousands of rows, not for millions.

## Edge cases handled

- Empty states: no expenses at all, no results for the current filters (with a "Clear filters" action), and an empty month in the summary.
- Invalid input is rejected server-side with clear messages (HTTP 400): blank title, title > 100 characters, non-numeric / zero / negative / `NaN` amounts, more than 2 decimal places, huge amounts, unknown category, impossible dates (e.g. 30 Feb), years outside 1900 to 2100, note > 2000 characters, malformed JSON, invalid month.
- Date ranges: `from` after `to` shows an inline message; `from` only, `to` only and single-day ranges work; ranges are inclusive; the summary handles the December to January rollover.
- `%` and `_` in the title search are literal.
- Editing or deleting a missing expense returns 404; out-of-order responses from rapid filter typing are ignored.

## Done vs. skipped

Done: everything in the brief, plus a month picker, a filtered total, accent-insensitive search and a small unit test suite (extras).

Skipped on purpose: authentication / multi-user, deployment, pagination, multi-currency, CSV export, a browser (end-to-end) test suite.

## Known rough edges

- "Today" and "this month" use the server's clock and timezone (same machine in normal use).
- No pagination: the list renders every matching expense.
- Title search compares accent-stripped, case-folded text; it is not locale-aware collation.
- Delete has no undo once confirmed.
- The server binds to `127.0.0.1` only, so other devices cannot reach it (intentional).
- The UI has been checked by reading and API testing, not by an automated browser test.
