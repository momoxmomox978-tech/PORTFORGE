#!/usr/bin/env python3
"""PORTFORGE local training API with vulnerable and defensive access-control examples."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from urllib.parse import urlparse

VERSION = "1.0.5"
FLAG = os.environ.get("PORTFORGE_FLAG", "PF{intermediate_local_lab}")
RECORDS = {
    1: {"id": 1, "owner": "trainee", "note": "Welcome to the records exercise."},
    2: {"id": 2, "owner": "instructor", "note": "Restricted training record", "flag": FLAG},
}


class Handler(BaseHTTPRequestHandler):
    server_version = "PORTFORGE-Lab/1.0.5"
    sys_version = ""

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        self.end_headers()
        # Record the response even if the client disconnects while the body is being sent.
        try:
            self.wfile.write(body)
        finally:
            self._audit_response(status)

    def _audit_response(self, status):
        path = urlparse(self.path).path
        if path == "/health":
            route = "health"
        elif path == "/":
            route = "metadata"
        elif path.startswith("/api/records/"):
            route = "vulnerable_record"
        elif path.startswith("/secure/records/"):
            route = "secure_record"
        else:
            route = "unmatched"
        # Deliberately omit client IP, headers, identity, query strings, IDs and response data.
        event = {
            "event": "api_response",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "method": self.command,
            "route": route,
            "status": status,
        }
        print(json.dumps(event, separators=(",", ":")), flush=True)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/health":
            self.send_json(200, {"status": "ok", "service": "portforge-lab", "version": VERSION})
            return
        if path == "/":
            self.send_json(200, {
                "project": "PORTFORGE",
                "version": VERSION,
                "level": "Intermediate",
                "challenge": "Broken object-level authorization",
                "routes": {
                    "vulnerable_example": "/api/records/1",
                    "fixed_example": "/secure/records/1"
                },
                "identity_header": "X-Lab-User (training identity only)",
                "scope": "This container only. Do not test other hosts or ports."
            })
            return
        if path.startswith("/api/records/"):
            self._get_record(path, enforce_owner=False)
            return
        if path.startswith("/secure/records/"):
            self._get_record(path, enforce_owner=True)
            return
        self.send_json(404, {"error": "not found"})

    def _get_record(self, path, enforce_owner):
        raw_id = path.rsplit("/", 1)[1]
        # Bound the input before int() to avoid oversized-decimal conversion failures.
        if len(raw_id) > 10 or not raw_id.isascii() or not raw_id.isdecimal():
            self.send_json(400, {"error": "record ID must be a positive integer"})
            return
        record_id = int(raw_id)
        if record_id < 1:
            self.send_json(400, {"error": "record ID must be a positive integer"})
            return
        record = RECORDS.get(record_id)
        if record is None:
            self.send_json(404, {"error": "record not found"})
            return
        if enforce_owner:
            # Defensive example: check authorization on every object request.
            lab_user = self.headers.get("X-Lab-User", "")
            if not lab_user or lab_user != record["owner"]:
                self.send_json(403, {"error": "forbidden", "lesson": "object ownership must be checked"})
                return
        else:
            # Intentional local training flaw: object ownership is not checked.
            pass
        self.send_json(200, record)

    def log_message(self, fmt, *args):
        # Avoid default access logs, which include raw request targets and query strings.
        return


if __name__ == "__main__":
    host = "0.0.0.0"  # Container interface only; host publication is loopback-only.
    port = int(os.environ.get("PORTFORGE_PORT", "8080"))
    ThreadingHTTPServer((host, port), Handler).serve_forever()
