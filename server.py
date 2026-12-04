"""HTTP layer: routing, JSON in/out, static page."""
import json
import os
import sys
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import config
import db
from validation import ApiError, validate_expense


class Handler(BaseHTTPRequestHandler):
    server_version = "ExpenseTracker/2.0"

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))

    def send_json(self, obj, status=200):
        body = json.dumps(obj).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_json(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            raise ApiError("Bad Content-Length.")
        if length > 100_000:
            raise ApiError("Request too large.", 413)
        try:
            return json.loads(self.rfile.read(length) or b"null")
        except (ValueError, UnicodeDecodeError):
            raise ApiError("Request body is not valid JSON.")

    def expense_id(self, path):
        tail = path[len("/api/expenses/"):]
        if not tail.isdigit():
            raise ApiError("Expense not found.", 404)
        return int(tail)

    def route(self, method):
        url = urlparse(self.path)
        path, q = url.path, parse_qs(url.query)
        arg = lambda name: q.get(name, [""])[0]

        if method == "GET" and path in ("/", "/index.html"):
            with open(os.path.join(config.BASE_DIR, "static", "index.html"), "rb") as f:
                body = f.read()
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if method == "GET" and path == "/api/config":
            return self.send_json({"categories": config.CATEGORIES, "currency": config.CURRENCY,
                                   "today": date.today().isoformat()})
        if method == "GET" and path == "/api/summary":
            return self.send_json(db.month_summary(arg("month")))
        if path == "/api/expenses":
            if method == "GET":
                return self.send_json(db.list_expenses(
                    arg("category"), arg("from"), arg("to"), arg("q")))
            if method == "POST":
                return self.send_json(db.insert_expense(*validate_expense(self.read_json())), 201)
        if path.startswith("/api/expenses/"):
            eid = self.expense_id(path)
            if method == "PUT":
                return self.send_json(db.update_expense(eid, *validate_expense(self.read_json())))
            if method == "DELETE":
                db.delete_expense(eid)
                return self.send_json({"deleted": eid})
        raise ApiError("Not found.", 404)

    def handle_any(self, method):
        try:
            self.route(method)
        except ApiError as e:
            self.send_json({"error": e.message}, e.status)
        except Exception as e:  # last-resort guard so one bad request never kills the server
            sys.stderr.write(f"Unhandled error: {e!r}\n")
            self.send_json({"error": "Internal server error."}, 500)

    def do_GET(self): self.handle_any("GET")
    def do_POST(self): self.handle_any("POST")
    def do_PUT(self): self.handle_any("PUT")
    def do_DELETE(self): self.handle_any("DELETE")


def run():
    srv = ThreadingHTTPServer(("127.0.0.1", config.PORT), Handler)
    print(f"Expense tracker running at http://127.0.0.1:{config.PORT}  (Ctrl+C to stop)")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
