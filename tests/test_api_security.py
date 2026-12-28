import importlib.util
import io
import json
import threading
import unittest
from contextlib import redirect_stdout
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("portforge_security_app", ROOT / "portforge" / "app.py")
APP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(APP)


class APISecurityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), APP.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base = "http://127.0.0.1:%s" % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request_json(self, path, headers=None):
        route, separator, query = path.partition("?")
        target = self.base + quote(route, safe="/")
        if separator:
            target += "?" + query
        request = Request(target, headers=headers or {})
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.loads(response.read().decode("utf-8")), response.headers

    def test_health_reports_current_version(self):
        status, payload, _ = self.request_json("/health")
        self.assertEqual(status, 200)
        self.assertEqual(payload["version"], "1.0.6")

    def test_root_metadata_reports_current_version(self):
        status, payload, _ = self.request_json("/")
        self.assertEqual(status, 200)
        self.assertEqual(payload["version"], "1.0.6")
        self.assertEqual(payload["project"], "PORTFORGE")

    def test_security_headers_are_present(self):
        status, _, headers = self.request_json("/")
        self.assertEqual(status, 200)
        self.assertEqual(headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(headers["X-Frame-Options"], "DENY")
        self.assertEqual(headers["Referrer-Policy"], "no-referrer")
        self.assertIn("default-src 'none'", headers["Content-Security-Policy"])
        self.assertNotIn("Python/", headers.get("Server", ""))

    def test_secure_route_denies_wrong_owner(self):
        status, payload, _ = self.request_json("/secure/records/2", {"X-Lab-User": "trainee"})
        self.assertEqual(status, 403)
        self.assertEqual(payload["error"], "forbidden")

    def test_secure_route_allows_owner(self):
        status, payload, _ = self.request_json("/secure/records/2", {"X-Lab-User": "instructor"})
        self.assertEqual(status, 200)
        self.assertEqual(payload["owner"], "instructor")

    def test_vulnerable_route_remains_training_example(self):
        status, payload, _ = self.request_json("/api/records/2")
        self.assertEqual(status, 200)
        self.assertIn("flag", payload)

    def test_rejects_non_numeric_record_ids(self):
        status, payload, _ = self.request_json("/secure/records/not-a-number")
        self.assertEqual(status, 400)
        self.assertIn("positive integer", payload["error"])

    def test_rejects_oversized_record_ids_without_crashing(self):
        status, payload, _ = self.request_json("/secure/records/" + ("9" * 5000))
        self.assertEqual(status, 400)
        self.assertIn("positive integer", payload["error"])

    def test_rejects_unicode_digits(self):
        status, payload, _ = self.request_json("/secure/records/٢")
        self.assertEqual(status, 400)
        self.assertIn("positive integer", payload["error"])


    def test_unsupported_methods_return_json_405(self):
        for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE", "CONNECT"):
            request = Request(self.base + "/secure/records/2", data=b"{}" if method in ("POST", "PUT", "PATCH") else None,
                              method=method, headers={"Content-Type": "application/json"})
            try:
                response = urlopen(request, timeout=3)
            except HTTPError as error:
                response = error
            with response:
                payload = json.loads(response.read().decode("utf-8"))
                self.assertEqual(response.status, 405, method)
                self.assertEqual(payload["error"], "method not allowed", method)
                self.assertEqual(response.headers["Allow"], "GET")
                self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")
                self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_head_returns_empty_405_with_security_headers(self):
        request = Request(self.base + "/health", method="HEAD")
        try:
            response = urlopen(request, timeout=3)
        except HTTPError as error:
            response = error
        with response:
            self.assertEqual(response.status, 405)
            self.assertEqual(response.read(), b"")
            self.assertEqual(response.headers["Allow"], "GET")
            self.assertTrue(response.headers["X-Request-ID"])
            self.assertEqual(response.headers["Cache-Control"], "no-store")

    def test_allow_header_only_appears_on_method_errors(self):
        _, _, headers = self.request_json("/health")
        self.assertNotIn("Allow", headers)
        _, _, headers = self.request_json("/missing")
        self.assertNotIn("Allow", headers)

    def test_request_id_matches_audit_event(self):
        output = io.StringIO()
        with redirect_stdout(output):
            _, _, headers = self.request_json("/health")
        event = json.loads(output.getvalue().strip().splitlines()[-1])
        self.assertEqual(headers["X-Request-ID"], event["request_id"])

    def test_audit_log_is_structured_and_does_not_leak_identity(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.request_json("/secure/records/2?private=query", {"X-Lab-User": "private-user"})
        event = json.loads(output.getvalue().strip().splitlines()[-1])
        self.assertEqual(event["event"], "api_response")
        self.assertEqual(event["route"], "secure_record")
        self.assertEqual(event["status"], 403)
        self.assertNotIn("private-user", output.getvalue())
        self.assertNotIn("private=query", output.getvalue())
        _, _, headers = self.request_json("/health")
        self.assertTrue(headers["X-Request-ID"])
        self.assertNotIn('"id"', event)
        self.assertTrue(event["request_id"])


    def test_challenge_catalog_lists_available_local_exercise(self):
        status, payload, headers = self.request_json("/api/challenges")
        self.assertEqual(status, 200)
        self.assertEqual(payload["count"], 1)
        challenge = payload["challenges"][0]
        self.assertEqual(challenge["id"], "bola-01")
        self.assertEqual(challenge["status"], "available")
        self.assertEqual(challenge["vulnerable_route"], "/api/records/{id}")
        self.assertEqual(challenge["defensive_route"], "/secure/records/{id}")
        self.assertTrue(headers["X-Request-ID"])

    def test_challenge_catalog_is_reflected_in_root_metadata(self):
        status, payload, _ = self.request_json("/")
        self.assertEqual(status, 200)
        self.assertEqual(payload["routes"]["challenge_catalog"], "/api/challenges")

    def test_challenge_catalog_has_distinct_audit_route(self):
        output = io.StringIO()
        with redirect_stdout(output):
            self.request_json("/api/challenges")
        event = json.loads(output.getvalue().strip().splitlines()[-1])
        self.assertEqual(event["route"], "challenge_catalog")
        self.assertEqual(event["status"], 200)



if __name__ == "__main__":
    unittest.main()
