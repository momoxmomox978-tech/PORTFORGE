import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class SourcePolicyTests(unittest.TestCase):
    def test_compose_has_exactly_one_loopback_port_mapping(self):
        text = (ROOT / "docker-compose.yml").read_text()
        ports_section = text.split("    ports:\n", 1)[1].split("\n    restart:", 1)[0]
        mappings = [line.strip() for line in ports_section.splitlines()
                    if line.strip().startswith('- "')]
        self.assertEqual(mappings, ['- "127.0.0.1:8080:8080/tcp"'])

    def test_no_host_networking(self):
        text = (ROOT / "docker-compose.yml").read_text()
        self.assertNotIn("network_mode: host", text)

    def test_service_has_no_external_dependencies(self):
        text = (ROOT / "Dockerfile").read_text()
        self.assertIn("python:3.12.16-alpine3.25", text)
        self.assertNotIn("pip install", text)

    def test_dockerfile_has_healthcheck(self):
        text = (ROOT / "Dockerfile").read_text()
        self.assertIn("HEALTHCHECK", text)

    def test_compose_has_resource_limits(self):
        text = (ROOT / "docker-compose.yml").read_text()
        self.assertIn("pids_limit: 128", text)
        self.assertIn("mem_limit: 256m", text)
        self.assertIn("cpus: 1.0", text)

    def test_compose_does_not_fix_container_name(self):
        text = (ROOT / "docker-compose.yml").read_text()
        self.assertNotIn("container_name:", text)

    def test_challenge_flag_is_local_training_value(self):
        text = (ROOT / "docker-compose.yml").read_text()
        self.assertIn("PF{intermediate_local_lab}", text)


if __name__ == "__main__":
    unittest.main()
