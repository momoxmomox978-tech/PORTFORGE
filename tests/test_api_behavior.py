import contextlib
import importlib.util
import io
import json
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from http.server import ThreadingHTTPServer
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("portforge_app", ROOT / "portforge" / "app.py")
APP = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(APP)


class ApiBehaviorTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), APP.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.port = cls.server.server_address[1]

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=2)

    def request(self, path, user=None, method="GET"):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=2)
        headers = {"X-Lab-User": user} if user else {}
        conn.request(method, path, headers=headers)
        response = conn.getresponse()
        body = response.read()
        result = {
            "status": response.status,
            "body": body,
            "headers": {key.lower(): value for key, value in response.getheaders()},
        }
        conn.close()
        return result

    def test_health_endpoint_and_version(self):
        result = self.request("/health")
        self.assertEqual(result["status"], 200)
        payload = json.loads(result["body"])
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["service"], "portforge-lab")
        self.assertEqual(payload["version"], "1.0.6")

    def test_metadata_discloses_only_lab_routes_and_scope(self):
        result = self.request("/")
        self.assertEqual(result["status"], 200)
        payload = json.loads(result["body"])
        self.assertEqual(payload["project"], "PORTFORGE")
        self.assertIn("/api/records/1", payload["routes"]["vulnerable_example"])
        self.assertIn("/secure/records/1", payload["routes"]["fixed_example"])
        self.assertIn("This container only", payload["scope"])

    def test_fixed_route_denies_missing_identity(self):
        self.assertEqual(self.request("/secure/records/1")["status"], 404)

    def test_fixed_route_denies_wrong_owner(self):
        self.assertEqual(self.request("/secure/records/2", user="trainee")["status"], 404)

    def test_fixed_route_allows_record_owner(self):
        result = self.request("/secure/records/1", user="trainee")
        self.assertEqual(result["status"], 200)
        self.assertIn(b"Welcome to the records exercise", result["body"])

    def test_vulnerable_route_remains_intentionally_exposed_for_local_lesson(self):
        result = self.request("/api/records/2")
        self.assertEqual(result["status"], 200)
        self.assertIn(b"PF{intermediate_local_lab}", result["body"])

    def test_unknown_record_is_not_found(self):
        self.assertEqual(self.request("/secure/records/999", user="trainee")["status"], 404)

    def test_invalid_record_ids_are_rejected(self):
        for record_id in ("0", "-1", "1.2", "abc", "12345678901"):
            with self.subTest(record_id=record_id):
                self.assertEqual(self.request(f"/secure/records/{record_id}", user="trainee")["status"], 400)
        for record_id in ("１２", "٢"):
            with self.subTest(record_id=record_id):
                encoded = quote(record_id, safe="")
                self.assertEqual(self.request(f"/secure/records/{encoded}", user="trainee")["status"], 400)

    def test_query_string_does_not_change_route_resolution(self):
        result = self.request("/health?probe=1")
        self.assertEqual(result["status"], 200)

    def test_json_responses_include_security_and_correlation_headers(self):
        result = self.request("/health")
        headers = result["headers"]
        self.assertRegex(headers["x-request-id"], r"^[0-9a-f]{32}$")
        self.assertEqual(headers["cache-control"], "no-store")
        self.assertEqual(headers["x-content-type-options"], "nosniff")
        self.assertEqual(headers["x-frame-options"], "DENY")
        self.assertEqual(headers["referrer-policy"], "no-referrer")
        self.assertIn("default-src 'none'", headers["content-security-policy"])
        self.assertTrue(headers["content-type"].startswith("application/json"))
        self.assertEqual(int(headers["content-length"]), len(result["body"]))

    def test_each_response_gets_a_fresh_request_id(self):
        first = self.request("/health")["headers"]["x-request-id"]
        second = self.request("/health")["headers"]["x-request-id"]
        self.assertNotEqual(first, second)

    def test_head_is_bodyless_and_rejected(self):
        result = self.request("/health", method="HEAD")
        self.assertEqual(result["status"], 405)
        self.assertEqual(result["body"], b"")
        self.assertEqual(result["headers"]["content-length"], "0")
        self.assertEqual(result["headers"]["allow"], "GET")
        self.assertIn("x-request-id", result["headers"])

    def test_unsupported_methods_return_consistent_405(self):
        for method in ("POST", "PUT", "PATCH", "DELETE", "OPTIONS", "TRACE"):
            with self.subTest(method=method):
                result = self.request("/health", method=method)
                self.assertEqual(result["status"], 405)
                self.assertEqual(result["headers"]["allow"], "GET")
                self.assertEqual(json.loads(result["body"])["error"], "method not allowed")
                self.assertIn("x-request-id", result["headers"])

    def test_unknown_paths_return_json_404(self):
        result = self.request("/not-a-route")
        self.assertEqual(result["status"], 404)
        self.assertEqual(json.loads(result["body"])["error"], "not found")
        self.assertIn("x-request-id", result["headers"])


if __name__ == "__main__":
    unittest.main()
