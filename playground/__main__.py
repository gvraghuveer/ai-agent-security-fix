"""Serve the Break Me page. Run it from the repository folder:

    .\.venv\bin\python.exe -m playground

Only Python's standard library is used, so nothing needs installing.
"""

import json
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .engine import run_attack

PAGE = Path(__file__).with_name("page.html")
HOST, PORT = "127.0.0.1", 8000


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body, kind):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path in ("/", "/index.html"):
            self._send(200, PAGE.read_bytes(), "text/html; charset=utf-8")
        else:
            self._send(404, "Not found", "text/plain")

    def do_POST(self):
        if self.path != "/run":
            self._send(404, "Not found", "text/plain")
            return
        try:
            data = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            outcome = run_attack(
                str(data.get("message", "")),
                data.get("customer_id") or None,
                data.get("lead"),
                bool(data.get("manager_says_yes")),
            )
        except (ValueError, KeyError, TypeError):
            self._send(400, json.dumps({"error": "That request did not make sense."}), "application/json")
            return
        self._send(200, json.dumps(outcome), "application/json")

    def log_message(self, *args):
        pass  # keep the terminal quiet


if __name__ == "__main__":
    address = f"http://{HOST}:{PORT}"
    print(f"Break Me is running at {address}  (press Ctrl+C to stop)")
    webbrowser.open(address)
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()
