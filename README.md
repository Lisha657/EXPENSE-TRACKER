# Expense Tracker

A local, single-user expense tracking application built with Python, SQLite, and vanilla JavaScript. It supports expense management, filtering, pagination, and monthly summaries. Amounts are displayed in Indian rupees and stored as integer paise to avoid floating-point precision errors.

## Run

Requires Python 3.8 or newer. No external dependencies are required.

```bash
git clone https://github.com/Lisha657/EXPENSE-TRACKER.git
cd EXPENSE-TRACKER
python app.py
```

Open `http://127.0.0.1:8000` in your browser. Stop the server with `Ctrl+C`.

Data is stored locally in `expenses.db` and persists between restarts.

## Verify

Run the automated tests:

```bash
python -m unittest discover -s tests -v
```

Tests cover validation, database operations, filtering, sorting, monthly summaries, and persistence.

## Choices and limitations

- Python's built-in HTTP server and SQLite keep setup dependency-free. The trade-off is that request routing and response handling are implemented manually rather than through a web framework.
- Vanilla JavaScript avoids frontend build tooling and framework overhead.
- Amounts are stored as integer paise to prevent floating-point rounding errors.
- Category and date filtering are handled through SQLite queries; title search supports case-insensitive and accent-insensitive partial matching.
- Pagination is supported for expense records.
- Authentication, multi-user access, cloud deployment, recurring expenses, and data export are outside the current scope.
- The application is intended for local use and is not configured for public deployment.
- Browser-based end-to-end testing is not included.

## Project structure

```text
expense-tracker/
├── app.py
├── config.py
├── server.py
├── validation.py
├── db.py
├── static/
│   └── index.html
├── tests/
│   └── test_app.py
├── .gitignore
└── README.md
```
## Data flow

The frontend communicates with the Python server through JSON endpoints. The server validates requests and delegates database operations to SQLite. Monetary values are converted between rupees and paise at the application boundary.

