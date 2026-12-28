import json
import unittest
from unittest.mock import patch

import portforge


class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class HealthCheckTests(unittest.TestCase):
    def setUp(self):
        self.payload = {
            "status": "ok",
            "service": "portforge-lab",
            "version": portforge.EXPECTED_VERSION,
        }

    @patch("portforge.time.sleep")
    @patch("portforge.urlopen")
    def test_retries_transient_startup_failure(self, urlopen, sleep):
        urlopen.side_effect = [ConnectionError("not ready"), FakeResponse(self.payload)]
        with patch("builtins.print"):
            portforge.check_health(retries=2, delay=0.25)
        self.assertEqual(urlopen.call_count, 2)
        sleep.assert_called_once_with(0.25)

    @patch("portforge.urlopen")
    def test_rejects_wrong_service_version(self, urlopen):
        payload = dict(self.payload, version="0.0.0")
        urlopen.return_value = FakeResponse(payload)
        with self.assertRaises(SystemExit):
            portforge.check_health(retries=1, delay=0)

    def test_rejects_zero_or_invalid_retries(self):
        for retries in (0, -1, True, 1.5):
            with self.subTest(retries=retries), self.assertRaises(ValueError):
                portforge.check_health(retries=retries)

    def test_rejects_negative_or_invalid_delay(self):
        for delay in (-0.1, True, "1"):
            with self.subTest(delay=delay), self.assertRaises(ValueError):
                portforge.check_health(delay=delay)


if __name__ == "__main__":
    unittest.main()
