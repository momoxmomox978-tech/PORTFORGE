#!/usr/bin/env python3
"""PORTFORGE local training API with vulnerable and defensive access-control examples."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from urllib.parse import urlparse
from uuid import uuid4

VERSION = "1.0.6"
FLAG = os.environ.get("PORTFORGE_FLAG", "PF{intermediate_local_lab}")
RECORDS = {
    1: {"id": 1, "owner": "trainee", "note": "Welcome to the records exercise."},
    2: {"id": 2, "owner": "instructor", "note": "Restricted training record", "flag": FLAG},
}
CHALLENGES = [
    {
        "id": "bola-01",
        "title": "Broken Object-Level Authorization",
        "difficulty": "Intermediate",
        "objective": "Understand why every object request needs an ownership check.",
        "vulnerable_route": "/api/records/{id}",
        "defensive_route": "/secure/records/{id}",
        "status": "available",
    }
]


class Handler(BaseHTTPRequestHandler):
    server_version = "PORTFORGE-Lab/1.0.6"
    sys_version = ""

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        request_id = uuid4().hex
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Request-ID", request_id)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        if status == 405:
            self.send_header("Allow", "GET")
        self.end_headers()
        try:
            self.wfile.write(body)
        finally:
            self._audit_response(status, request_id)

    def _audit_response(self, status, request_id):
        path = urlparse(self.path).path
        if path == "/health":
            route = "health"
        elif path == "/":
            route = "metadata"
        elif path == "/api/challenges":
            route = "challenge_catalog"
        elif path.startswith("/api/records/"):
            route = "vulnerable_record"
        elif path.startswith("/secure/records/"):
            route = "secure_record"
        else:
            route = "unmatched"
        event = {
            "event": "api_response",
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "request_id": request_id,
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
                    "challenge_catalog": "/api/challenges",
                    "vulnerable_example": "/api/records/1",
                    "fixed_example": "/secure/records/1"
                },
                "identity_header": "X-Lab-User (training identity only)",
                "scope": "This container only. Do not test other hosts or ports."
            })
            return
        if path == "/api/challenges":
            self.send_json(200, {"count": len(CHALLENGES), "challenges": CHALLENGES})
            return
        if path.startswith("/api/records/"):
            self._get_record(path, enforce_owner=False)
            return
        if path.startswith("/secure/records/"):
            self._get_record(path, enforce_owner=True)
            return
        self.send_json(404, {"error": "not found"})

    def _method_not_allowed(self):
        self.send_json(405, {"error": "method not allowed", "allowed": ["GET"]})

    def do_HEAD(self):
        request_id = uuid4().hex
        self.send_response(405)
        self.send_header("Content-Length", "0")
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Request-ID", request_id)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Content-Security-Policy", "default-src 'none'; frame-ancestors 'none'")
        self.send_header("Allow", "GET")
        self.end_headers()
        self._audit_response(405, request_id)

    do_POST = _method_not_allowed
    do_PUT = _method_not_allowed
    do_PATCH = _method_not_allowed
    do_DELETE = _method_not_allowed
    do_OPTIONS = _method_not_allowed
    do_TRACE = _method_not_allowed
    do_CONNECT = _method_not_allowed

    def _get_record(self, path, enforce_owner):
        raw_id = path.rsplit("/", 1)[1]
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
            lab_user = self.headers.get("X-Lab-User", "")
            if not lab_user or lab_user != record["owner"]:
                self.send_json(403, {"error": "forbidden", "lesson": "object ownership must be checked"})
                return
        self.send_json(200, record)

    def log_message(self, fmt, *args):
        return


if __name__ == "__main__":
    host = os.environ.get("PORTFORGE_HOST", "127.0.0.1")
    raw_port = os.environ.get("PORTFORGE_PORT", "8080")
    try:
        port = int(raw_port)
    except ValueError:
        raise SystemExit("PORTFORGE_PORT must be an integer")
    if not 1 <= port <= 65535:
        raise SystemExit("PORTFORGE_PORT must be between 1 and 65535")
    ThreadingHTTPServer((host, port), Handler).serve_forever()
