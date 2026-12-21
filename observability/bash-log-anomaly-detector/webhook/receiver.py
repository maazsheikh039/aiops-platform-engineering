#!/usr/bin/env python3
"""Minimal webhook receiver used as a local stand-in for an alerting service."""
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

DATA_DIR = os.environ.get("DATA_DIR", "/data")
ALERTS = os.path.join(DATA_DIR, "alerts.jsonl")
FAIL_FLAG = os.path.join(DATA_DIR, "FAIL")


class Handler(BaseHTTPRequestHandler):
    def _reply(self, code, body, ctype="application/json"):
        data = body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path == "/health":
            self._reply(200, json.dumps({"status": "ok"}))
        elif self.path == "/alerts":
            content = ""
            if os.path.exists(ALERTS):
                with open(ALERTS) as fh:
                    content = fh.read()
            self._reply(200, content, "application/x-ndjson")
        else:
            self._reply(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        if self.path != "/alert":
            self._reply(404, json.dumps({"error": "not found"}))
            return
        if os.path.exists(FAIL_FLAG):
            self._reply(503, json.dumps({"error": "simulated outage"}))
            return
        length = int(self.headers.get("Content-Length", "0"))
        raw = self.rfile.read(length)
        try:
            doc = json.loads(raw)
        except ValueError:
            self._reply(400, json.dumps({"error": "invalid json"}))
            return
        with open(ALERTS, "a") as fh:
            fh.write(json.dumps(doc, sort_keys=True) + "\n")
        self._reply(202, json.dumps({"status": "accepted"}))

    def log_message(self, fmt, *args):
        sys.stderr.write("%s %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    HTTPServer(("0.0.0.0", 8080), Handler).serve_forever()
