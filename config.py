"""Settings. Override with environment variables (see README)."""
import os
from decimal import Decimal

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.environ.get("DB_PATH", os.path.join(BASE_DIR, "expenses.db"))
PORT = int(os.environ.get("PORT", "8000"))
CURRENCY = os.environ.get("CURRENCY", "INR")  # ISO code, display only
CATEGORIES = ["Food", "Transport", "Shopping", "Bills", "Entertainment", "Other"]
MAX_AMOUNT = Decimal("1000000000")  # guards against absurd input
