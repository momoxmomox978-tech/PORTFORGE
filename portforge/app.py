#!/usr/bin/env python3
"""PORTFORGE local training API with vulnerable and defensive access-control examples."""
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
import re
import socket
from urllib.parse import urlparse
from uuid import uuid4

VERSION = "1.0.6"
FLAG = os.environ.get("PORTFORGE_FLAG", "PF{intermediate_local_lab}")
RECORDS = {
    1: {"id": 1, "owner": "trainee", "note": "Welcome to the records exercise."},
    2: {"id": 2, "owner": "instructor", "note": "Restricted training record", "flag": FLAG},
}
RECORD_PATH = re.compile(r"^/(?:api|secure)/records/([1-9][0-9]{0,9})$")


class Handler(BaseHTTPRequestHandler):
    server_version = "PORTFORGE-Lab/1.0.6"
    sys_version = ""
    timeout = 5

    def setup(self):
        super().setup()
        self.connection.settimeout(self.timeout)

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
        # Audit before writing: a completed response must have a visible audit event.
        self._audit_response(status, request_id)
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError, socket.timeout):
            # The request is already audited; disconnected clients should not pollute stderr.
            return

    def send_error(self, code, message=None, explain=None):
        # BaseHTTPRequestHandler uses this for unknown methods and malformed requests.
        if code == 501:
            self.send_json(405, {"error": "method not allowed", "allowed": ["GET"]})
        elif code == 414:
            self.send_json(414, {"error": "request target too long"})
        else:
            self.send_json(code if 400 <= code < 500 else 400, {"error": "bad request"})

    def _audit_response(self, status, request_id):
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
                    "vulnerable_example": "/api/records/1",
                    "fixed_example": "/secure/records/1"
                },
                "identity_header": "X-Lab-User (training identity only)",
                "scope": "This container only. Do not test other hosts or ports."
            })
            return
        match = RECORD_PATH.fullmatch(path)
        if match:
            self._get_record(int(match.group(1)), enforce_owner=path.startswith("/secure/"))
            return
        if path.startswith(("/api/records/", "/secure/records/")):
            self.send_json(400, {"error": "record path must use a canonical positive integer ID"})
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

    def _get_record(self, record_id, enforce_owner):
        record = RECORDS.get(record_id)
        if record is None:
            self.send_json(404, {"error": "record not found"})
            return
        if enforce_owner:
            lab_user = self.headers.get("X-Lab-User", "")
            if not lab_user or lab_user != record["owner"]:
                # Keep object existence private on the defensive route.
                self.send_json(404, {"error": "record not found"})
                return
        self.send_json(200, record)

    def log_message(self, fmt, *args):
        return


class BoundedThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    request_queue_size = 32


if __name__ == "__main__":
    host = os.environ.get("PORTFORGE_HOST", "127.0.0.1")
    raw_port = os.environ.get("PORTFORGE_PORT", "8080")
    try:
        port = int(raw_port)
    except ValueError:
        raise SystemExit("PORTFORGE_PORT must be an integer")
    if not 1 <= port <= 65535:
        raise SystemExit("PORTFORGE_PORT must be between 1 and 65535")
    BoundedThreadingHTTPServer((host, port), Handler).serve_forever()
