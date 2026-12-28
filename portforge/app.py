#!/usr/bin/env python3
"""PORTFORGE training service: a deliberately flawed, local-only toy API."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from urllib.parse import urlparse

FLAG = os.environ.get("PORTFORGE_FLAG", "PF{intermediate_local_lab}")
RECORDS = {
    1: {"id": 1, "owner": "trainee", "note": "Welcome to the records exercise."},
    2: {"id": 2, "owner": "instructor", "note": "Restricted training record", "flag": FLAG},
}


class Handler(BaseHTTPRequestHandler):
    server_version = "PORTFORGE-Lab/1.0"

    def send_json(self, status, payload):
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/":
            self.send_json(200, {
                "project": "PORTFORGE",
                "version": "1.0.0",
                "level": "Intermediate",
                "challenge": "Record access control",
                "hint": "The records API uses numeric identifiers. Compare the sample record with nearby IDs.",
                "scope": "This container only. Do not test other hosts or ports."
            })
            return
        if path.startswith("/api/records/"):
            try:
                record_id = int(path.rsplit("/", 1)[1])
            except ValueError:
                self.send_json(400, {"error": "record ID must be numeric"})
                return
            record = RECORDS.get(record_id)
            if record is None:
                self.send_json(404, {"error": "record not found"})
                return
            # Intentional training flaw: authorization is not checked per record.
            self.send_json(200, record)
            return
        self.send_json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        print("%s - %s" % (self.address_string(), fmt % args), flush=True)


if __name__ == "__main__":
    host = "0.0.0.0"  # Container interface only; Docker publishes loopback on the host.
    port = int(os.environ.get("PORTFORGE_PORT", "8080"))
    ThreadingHTTPServer((host, port), Handler).serve_forever()
