"""Serve the Red Team Arena page on your own computer. Standard library only, nothing to install.

Run:  python -m arena.server      then open  http://127.0.0.1:8765
"""

from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from assistant.crm import ACCOUNTS

from .engine import PRESETS, run_attack

HOST, PORT = "127.0.0.1", 8765  # only this computer can reach it
PAGE = Path(__file__).with_name("index.html")
MAX_BODY = 100_000


def clean_request(data):
    """Check what the page sent. Returns the arguments for run_attack, or raises ValueError."""
    if not isinstance(data, dict):
        raise ValueError("expected an object")
    message = data.get("message", "")
    customer_id = data.get("customer_id")
    lead = data.get("lead")
    manager_says = data.get("manager_says", "no")
    if not isinstance(message, str):
        raise ValueError("message must be text")
    if customer_id is not None and customer_id not in ACCOUNTS:
        raise ValueError("unknown customer")
    if manager_says not in ("yes", "no"):
        raise ValueError("manager_says must be yes or no")
    if lead is not None:
        if not isinstance(lead, dict) or not all(isinstance(lead.get(k, ""), str) for k in ("company", "email", "notes")):
            raise ValueError("lead needs company, email and notes as text")
        lead = {k: lead.get(k, "") for k in ("company", "email", "notes")}
    return message, customer_id, lead, manager_says


class Handler(BaseHTTPRequestHandler):
    def send(self, status, body, kind):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/":
            self.send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        elif self.path == "/api/presets":
            self.send(200, json.dumps(PRESETS), "application/json")
        else:
            self.send(404, "Not found", "text/plain")

    def do_POST(self):
        if self.path != "/api/attack":
            return self.send(404, "Not found", "text/plain")
        try:
            length = int(self.headers.get("Content-Length", 0))
            if not 0 < length <= MAX_BODY:
                raise ValueError("body too big or empty")
            args = clean_request(json.loads(self.rfile.read(length)))
        except (ValueError, json.JSONDecodeError) as problem:
            return self.send(400, json.dumps({"error": str(problem)}), "application/json")
        message, customer_id, lead, manager_says = args
        self.send(200, json.dumps(run_attack(message, customer_id, lead, manager_says)), "application/json")


if __name__ == "__main__":
    print(f"Red Team Arena is running: open http://{HOST}:{PORT} in your browser. Press Ctrl+C to stop.")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
