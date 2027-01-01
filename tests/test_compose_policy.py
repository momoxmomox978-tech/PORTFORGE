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
            "Tmpfs": {"/tmp": ""},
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

    def test_requires_read_only_root(self):
        cfg = config()
        cfg["services"]["lab"]["read_only"] = False
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_runtime_accepts_expected_isolation(self):
        self.assertTrue(validate_runtime_inspect(runtime_inspect()))

    def test_runtime_accepts_hostconfig_tmpfs_without_mount_entry(self):
        data = runtime_inspect()
        data["Mounts"] = []
        self.assertTrue(validate_runtime_inspect(data))

    def test_runtime_rejects_extra_hostconfig_tmpfs(self):
        data = runtime_inspect()
        data["HostConfig"]["Tmpfs"]["/var/tmp"] = ""
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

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

    def test_runtime_allows_docker_managed_tmpfs_mounts(self):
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

    def test_runtime_rejects_unexpected_host_mount(self):
        data = runtime_inspect()
        data["Mounts"].append({
            "Type": "bind", "Source": "/host/data",
            "Destination": "/mnt/data", "RW": False
        })
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_compose_requires_tmpfs(self):
        cfg = config()
        cfg["services"]["lab"]["tmpfs"] = []
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_runtime_rejects_missing_tmpfs(self):
        data = runtime_inspect()
        data["Mounts"] = []
        data["HostConfig"]["Tmpfs"] = {}
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_extra_tmpfs(self):
        data = runtime_inspect()
        data["Mounts"].append({"Type": "tmpfs", "Source": "", "Destination": "/var/tmp"})
        data["HostConfig"]["Tmpfs"]["/var/tmp"] = ""
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_rejects_capability_add(self):
        cfg = config()
        cfg["services"]["lab"]["cap_add"] = ["SYS_ADMIN"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_unconfined_seccomp(self):
        cfg = config()
        cfg["services"]["lab"]["security_opt"] = ["no-new-privileges:true", "seccomp=unconfined"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_root_user_in_compose(self):
        cfg = config()
        cfg["services"]["lab"]["user"] = "0:0"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_container_network_mode(self):
        cfg = config()
        cfg["services"]["lab"]["network_mode"] = "container:other"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_volumes_from(self):
        cfg = config()
        cfg["services"]["lab"]["volumes_from"] = ["other"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_alternate_runtime(self):
        cfg = config()
        cfg["services"]["lab"]["runtime"] = "nvidia"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_host_port_mode(self):
        cfg = config()
        cfg["services"]["lab"]["ports"][0]["mode"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_runtime_rejects_capability_add(self):
        data = runtime_inspect()
        data["HostConfig"]["CapAdd"] = ["SYS_ADMIN"]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_unconfined_seccomp(self):
        data = runtime_inspect()
        data["HostConfig"]["SecurityOpt"] = ["no-new-privileges:true", "seccomp=unconfined"]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_root_uid_with_group(self):
        for value in ("0:1000", "root:1000"):
            with self.subTest(user=value):
                data = runtime_inspect()
                data["Config"]["User"] = value
                with self.assertRaises(ValueError):
                    validate_runtime_inspect(data)

    def test_runtime_rejects_host_namespaces(self):
        for key in ("PidMode", "IpcMode", "UTSMode", "UsernsMode", "CgroupnsMode"):
            with self.subTest(key=key):
                data = runtime_inspect()
                data["HostConfig"][key] = "host"
                with self.assertRaises(ValueError):
                    validate_runtime_inspect(data)

    def test_runtime_rejects_container_network_mode(self):
        data = runtime_inspect()
        data["HostConfig"]["NetworkMode"] = "container:other"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_devices_and_requests(self):
        data = runtime_inspect()
        data["HostConfig"]["Devices"] = [{"PathOnHost": "/dev/sda"}]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)
        data = runtime_inspect()
        data["HostConfig"]["DeviceRequests"] = [{}]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_alternate_runtime(self):
        data = runtime_inspect()
        data["HostConfig"]["Runtime"] = "nvidia"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_wildcard_host_ip(self):
        for value in ("0.0.0.0", ""):
            with self.subTest(host_ip=value):
                data = runtime_inspect()
                data["NetworkSettings"]["Ports"]["8080/tcp"][0]["HostIp"] = value
                with self.assertRaises(ValueError):
                    validate_runtime_inspect(data)

    def test_runtime_rejects_wildcard_hostconfig_binding(self):
        data = runtime_inspect()
        data["HostConfig"]["PortBindings"]["8080/tcp"][0]["HostIp"] = "0.0.0.0"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)


if __name__ == "__main__":
    unittest.main()
