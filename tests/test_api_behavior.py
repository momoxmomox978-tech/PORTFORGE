import importlib.util
import threading
import unittest
from http.client import HTTPConnection
from pathlib import Path
from http.server import ThreadingHTTPServer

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

    def request(self, path, user=None):
        conn = HTTPConnection("127.0.0.1", self.port, timeout=2)
        headers = {"X-Lab-User": user} if user else {}
        conn.request("GET", path, headers=headers)
        response = conn.getresponse()
        body = response.read()
        status = response.status
        conn.close()
        return status, body

    def test_health_endpoint(self):
        status, body = self.request("/health")
        self.assertEqual(status, 200)
        self.assertIn(b'"status": "ok"', body)

    def test_fixed_route_denies_wrong_owner(self):
        status, _ = self.request("/secure/records/2", user="trainee")
        self.assertEqual(status, 403)

    def test_fixed_route_allows_record_owner(self):
        status, body = self.request("/secure/records/1", user="trainee")
        self.assertEqual(status, 200)
        self.assertIn(b"Welcome to the records exercise", body)

    def test_vulnerable_route_is_intentionally_exposed_for_local_lesson(self):
        status, body = self.request("/api/records/2")
        self.assertEqual(status, 200)
        self.assertIn(b"PF{intermediate_local_lab}", body)

    def test_unknown_record_is_not_found(self):
        status, _ = self.request("/secure/records/999", user="trainee")
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
