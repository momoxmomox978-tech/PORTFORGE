import unittest
from portforge import validate_compose_config


def config():
    return {"services": {"lab": {
        "ports": [{"published": "8080", "target": 8080, "host_ip": "127.0.0.1", "protocol": "tcp"}],
        "read_only": True, "cap_drop": ["ALL"], "security_opt": ["no-new-privileges:true"]
    }}}


class ComposePolicyTests(unittest.TestCase):
    def test_accepts_expected_config(self):
        self.assertTrue(validate_compose_config(config()))

    def test_rejects_extra_port(self):
        cfg = config()
        cfg["services"]["lab"]["ports"].append(dict(cfg["services"]["lab"]["ports"][0]))
        with self.assertRaises(ValueError): validate_compose_config(cfg)

    def test_rejects_public_bind(self):
        cfg = config()
        cfg["services"]["lab"]["ports"][0]["host_ip"] = "0.0.0.0"
        with self.assertRaises(ValueError): validate_compose_config(cfg)

    def test_rejects_host_network(self):
        cfg = config()
        cfg["services"]["lab"]["network_mode"] = "host"
        with self.assertRaises(ValueError): validate_compose_config(cfg)

    def test_rejects_privileged_mode(self):
        cfg = config()
        cfg["services"]["lab"]["privileged"] = True
        with self.assertRaises(ValueError): validate_compose_config(cfg)

    def test_rejects_host_mounts(self):
        cfg = config()
        cfg["services"]["lab"]["volumes"] = [".:/host"]
        with self.assertRaises(ValueError): validate_compose_config(cfg)

    def test_requires_read_only_root(self):
        cfg = config()
        cfg["services"]["lab"]["read_only"] = False
        with self.assertRaises(ValueError): validate_compose_config(cfg)


if __name__ == "__main__":
    unittest.main()
