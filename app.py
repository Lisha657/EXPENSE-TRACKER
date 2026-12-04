"""Entry point.  Run:  python app.py   ->  http://127.0.0.1:8000"""
from db import init_db
from server import run

if __name__ == "__main__":
    init_db()
    run()
