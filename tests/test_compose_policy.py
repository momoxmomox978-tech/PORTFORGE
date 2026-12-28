import unittest
from portforge import validate_compose_config, validate_runtime_inspect


def config():
    return {"services": {"lab": {
        "ports": [{"published": "8080", "target": 8080, "host_ip": "127.0.0.1", "protocol": "tcp"}],
        "read_only": True, "tmpfs": ["/tmp"], "cap_drop": ["ALL"], "security_opt": ["no-new-privileges:true"]
    }}}


def runtime_inspect():
    return {
        "State": {"Running": True},
        "Config": {"User": "10001"},
        "HostConfig": {
            "Privileged": False,
            "ReadonlyRootfs": True,
            "CapDrop": ["ALL"],
            "SecurityOpt": ["no-new-privileges:true"],
            "NetworkMode": "portforge_default",
            "Binds": [],
            "PortBindings": {"8080/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8080"}]}
        },
        "Mounts": [{"Type": "tmpfs", "Source": "", "Destination": "/tmp"}],
        "NetworkSettings": {
            "Ports": {"8080/tcp": [{"HostIp": "127.0.0.1", "HostPort": "8080"}]}
        }
    }


class ComposePolicyTests(unittest.TestCase):
    def test_accepts_expected_config(self):
        self.assertTrue(validate_compose_config(config()))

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

    def test_rejects_host_network(self):
        cfg = config()
        cfg["services"]["lab"]["network_mode"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_host_pid_namespace(self):
        cfg = config()
        cfg["services"]["lab"]["pid"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_device_passthrough(self):
        cfg = config()
        cfg["services"]["lab"]["devices"] = ["/dev/sda:/dev/sda"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_privileged_mode(self):
        cfg = config()
        cfg["services"]["lab"]["privileged"] = True
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_host_mounts(self):
        cfg = config()
        cfg["services"]["lab"]["volumes"] = [".:/host"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_missing_tmpfs(self):
        cfg = config()
        cfg["services"]["lab"]["tmpfs"] = []
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_additional_tmpfs_mount(self):
        cfg = config()
        cfg["services"]["lab"]["tmpfs"] = ["/tmp", "/var/tmp"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_requires_read_only_root(self):
        cfg = config()
        cfg["services"]["lab"]["read_only"] = False
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_runtime_accepts_expected_isolation(self):
        self.assertTrue(validate_runtime_inspect(runtime_inspect()))

    def test_runtime_rejects_privileged_container(self):
        data = runtime_inspect()
        data["HostConfig"]["Privileged"] = True
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_writable_root(self):
        data = runtime_inspect()
        data["HostConfig"]["ReadonlyRootfs"] = False
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_missing_capability_drop(self):
        data = runtime_inspect()
        data["HostConfig"]["CapDrop"] = []
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_public_port(self):
        data = runtime_inspect()
        data["NetworkSettings"]["Ports"]["8080/tcp"][0]["HostIp"] = "0.0.0.0"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_extra_published_port(self):
        data = runtime_inspect()
        data["NetworkSettings"]["Ports"]["9090/tcp"] = []
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_extra_host_port_binding(self):
        data = runtime_inspect()
        data["HostConfig"]["PortBindings"]["9090/tcp"] = []
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_missing_tmpfs(self):
        data = runtime_inspect()
        data["Mounts"] = []
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_host_pid_namespace(self):
        data = runtime_inspect()
        data["HostConfig"]["PidMode"] = "host"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_device_passthrough(self):
        data = runtime_inspect()
        data["HostConfig"]["Devices"] = [{"PathOnHost": "/dev/example"}]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_root_user(self):
        data = runtime_inspect()
        data["Config"]["User"] = "0"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_missing_user(self):
        data = runtime_inspect()
        data["Config"]["User"] = ""
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_host_bind_mounts(self):
        data = runtime_inspect()
        data["Mounts"] = [{"Type": "bind", "Source": "/", "Destination": "/host"}]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_unexpected_tmpfs_destination(self):
        data = runtime_inspect()
        data["Mounts"] = [{"Type": "tmpfs", "Source": "", "Destination": "/etc"}]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_allows_declared_tmpfs_mount(self):
        self.assertTrue(validate_runtime_inspect(runtime_inspect()))

    def test_runtime_allows_docker_managed_device_tmpfs_mounts(self):
        data = runtime_inspect()
        data["Mounts"].extend([
            {"Type": "tmpfs", "Source": "", "Destination": "/dev"},
            {"Type": "tmpfs", "Source": "", "Destination": "/dev/shm"},
        ])
        self.assertTrue(validate_runtime_inspect(data))

    def test_runtime_rejects_unexpected_tmpfs_mount(self):
        data = runtime_inspect()
        data["Mounts"].append({
            "Type": "tmpfs", "Source": "", "Destination": "/opt/extra"
        })
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)


    def test_runtime_allows_docker_managed_read_only_metadata_mounts(self):
        data = runtime_inspect()
        data["Mounts"].extend([
            {"Type": "bind", "Source": "/docker/hosts", "Destination": "/etc/hosts", "RW": False},
            {"Type": "bind", "Source": "/docker/hostname", "Destination": "/etc/hostname", "RW": False},
            {"Type": "bind", "Source": "/docker/resolv.conf", "Destination": "/etc/resolv.conf", "RW": False},
        ])
        self.assertTrue(validate_runtime_inspect(data))

    def test_runtime_rejects_writable_docker_metadata_mount(self):
        data = runtime_inspect()
        data["Mounts"].append({
            "Type": "bind", "Source": "/docker/hosts",
            "Destination": "/etc/hosts", "RW": True
        })
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_unexpected_read_only_host_mount(self):
        data = runtime_inspect()
        data["Mounts"].append({
            "Type": "bind", "Source": "/host/data",
            "Destination": "/mnt/data", "RW": False
        })
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)


if __name__ == "__main__":
    unittest.main()
