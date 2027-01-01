import unittest
from portforge import validate_compose_config, validate_runtime_inspect, _parse_compose_ps


def config():
    return {"services": {"lab": {
        "build": {"context": ".", "dockerfile": "Dockerfile"},
        "image": "portforge:1.0.6",
        "healthcheck": {"test": ["CMD", "python", "-c", "pass"]},
        "restart": "no",
        "ports": [{"published": "8080", "target": 8080, "host_ip": "127.0.0.1", "protocol": "tcp"}],
        "read_only": True, "tmpfs": ["/tmp"], "cap_drop": ["ALL"],
        "security_opt": ["no-new-privileges:true"],
        "mem_limit": "128m", "cpus": 0.5, "pids_limit": 64,
    }}}


def runtime_inspect():
    return {
        "State": {"Running": True},
        "Config": {"User": "10001"},
        "HostConfig": {
            "Privileged": False, "ReadonlyRootfs": True,
            "CapDrop": ["ALL"], "CapAdd": [],
            "SecurityOpt": ["no-new-privileges:true"],
            "NetworkMode": "portforge_default",
            "PidMode": "", "IpcMode": "", "UTSMode": "",
            "UsernsMode": "", "CgroupnsMode": "",
            "Devices": [], "DeviceRequests": [], "Runtime": "runc",
            "Binds": [], "Tmpfs": {"/tmp": ""},
            "Memory": 134217728, "NanoCpus": 500000000, "PidsLimit": 64,
            "PortBindings": {"8080/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8080"}]},
        },
        "Mounts": [{"Type": "tmpfs", "Source": "", "Destination": "/tmp"}],
        "NetworkSettings": {"Ports": {"8080/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8080"}]}},
    }


class ComposePolicyTests(unittest.TestCase):
    def test_accepts_expected_config(self):
        self.assertTrue(validate_compose_config(config()))

    def test_rejects_unknown_compose_keys(self):
        cfg = config()
        cfg["services"]["lab"]["cap_add"] = ["SYS_ADMIN"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_each_unsafe_compose_option(self):
        mutations = [
            ("security_opt", ["no-new-privileges:true", "seccomp=unconfined"]),
            ("user", "0:1000"), ("network_mode", "container:other"),
            ("volumes_from", ["other"]), ("runtime", "nvidia"),
            ("device_cgroup_rules", ["a *:* rwm"]), ("extra_hosts", ["host:1.2.3.4"]),
            ("sysctls", {"net.ipv4.ip_forward": "1"}),
            ("pid", "host"), ("ipc", "host"), ("uts", "host"),
        ]
        for key, value in mutations:
            with self.subTest(key=key):
                cfg = config()
                cfg["services"]["lab"][key] = value
                with self.assertRaises(ValueError):
                    validate_compose_config(cfg)

    def test_rejects_extra_port(self):
        cfg = config()
        cfg["services"]["lab"]["ports"].append(dict(cfg["services"]["lab"]["ports"][0]))
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_public_bind(self):
        cfg = config()
        cfg["services"]["lab"]["ports"][0]["host_ip"] = "0.0.0.0"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_port_host_mode(self):
        cfg = config()
        cfg["services"]["lab"]["ports"][0]["mode"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_resource_limit_changes(self):
        for key, value in (("mem_limit", "2g"), ("cpus", 2), ("pids_limit", 4096)):
            with self.subTest(key=key):
                cfg = config()
                cfg["services"]["lab"][key] = value
                with self.assertRaises(ValueError):
                    validate_compose_config(cfg)

    def test_rejects_missing_resource_limits(self):
        cfg = config()
        del cfg["services"]["lab"]["pids_limit"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_runtime_accepts_expected_isolation(self):
        self.assertTrue(validate_runtime_inspect(runtime_inspect()))

    def test_runtime_rejects_cap_add(self):
        data = runtime_inspect()
        data["HostConfig"]["CapAdd"] = ["SYS_ADMIN"]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_unconfined_security(self):
        data = runtime_inspect()
        data["HostConfig"]["SecurityOpt"].append("seccomp=unconfined")
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_root_uid_variants(self):
        for user in ("0", "0:1000", "root", "root:1000", "0:0"):
            with self.subTest(user=user):
                data = runtime_inspect()
                data["Config"]["User"] = user
                with self.assertRaises(ValueError):
                    validate_runtime_inspect(data)

    def test_runtime_rejects_host_or_shared_namespaces(self):
        for key, value in (("PidMode", "host"), ("IpcMode", "host"),
                           ("UTSMode", "host"), ("UsernsMode", "host"),
                           ("CgroupnsMode", "host"), ("NetworkMode", "container:other")):
            with self.subTest(key=key):
                data = runtime_inspect()
                data["HostConfig"][key] = value
                with self.assertRaises(ValueError):
                    validate_runtime_inspect(data)

    def test_runtime_rejects_devices_and_custom_runtime(self):
        for key, value in (("Devices", [{"PathOnHost": "/dev/sda"}]),
                           ("DeviceRequests", [{"Driver": "nvidia"}]),
                           ("Runtime", "nvidia")):
            with self.subTest(key=key):
                data = runtime_inspect()
                data["HostConfig"][key] = value
                with self.assertRaises(ValueError):
                    validate_runtime_inspect(data)

    def test_runtime_rejects_public_hostconfig_port_binding(self):
        data = runtime_inspect()
        data["HostConfig"]["PortBindings"]["8080/tcp"][0]["HostIp"] = "0.0.0.0"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_resource_limit_drift(self):
        for key, value in (("Memory", 0), ("NanoCpus", 0), ("PidsLimit", 10000)):
            with self.subTest(key=key):
                data = runtime_inspect()
                data["HostConfig"][key] = value
                with self.assertRaises(ValueError):
                    validate_runtime_inspect(data)

    def test_runtime_rejects_extra_mount(self):
        data = runtime_inspect()
        data["Mounts"].append({"Type": "bind", "Source": "/", "Destination": "/host", "RW": False})
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_extra_published_port(self):
        data = runtime_inspect()
        data["NetworkSettings"]["Ports"]["9090/tcp"] = []
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_compose_ps_accepts_json_array_and_json_lines(self):
        self.assertEqual(_parse_compose_ps('[{"ID":"a"},{"ID":"b"}]'), [{"ID": "a"}, {"ID": "b"}])
        self.assertEqual(_parse_compose_ps('{"ID":"a"}\n{"ID":"b"}'), [{"ID": "a"}, {"ID": "b"}])

    def test_compose_ps_accepts_single_object_and_empty_output(self):
        self.assertEqual(_parse_compose_ps('{"ID":"a"}'), [{"ID": "a"}])
        self.assertEqual(_parse_compose_ps("  \n "), [])

    def test_compose_ps_rejects_non_object_rows(self):
        for output in ('[1, 2]', '["not-an-object"]', '1'):
            with self.subTest(output=output):
                with self.assertRaises(ValueError):
                    _parse_compose_ps(output)

    def test_compose_ps_rejects_malformed_json_lines(self):
        with self.assertRaises(ValueError):
            _parse_compose_ps('{"ID":"a"}\nnot-json')


if __name__ == "__main__":
    unittest.main()
