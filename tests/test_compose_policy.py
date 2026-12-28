import unittest
from portforge import validate_compose_config, validate_runtime_inspect


def config():
    return {"services": {"lab": {
        "ports": [{"published": "8080", "target": 8080, "host_ip": "127.0.0.1", "protocol": "tcp"}],
        "read_only": True, "tmpfs": ["/tmp"], "cap_drop": ["ALL"], "security_opt": ["no-new-privileges:true"],
        "pids_limit": 128, "mem_limit": "256m", "cpus": 1.0
    }}}


def runtime_inspect():
    return {
        "State": {"Running": True},
        "Config": {"User": "10001"},
        "HostConfig": {
            "Privileged": False,
            "ReadonlyRootfs": True,
            "PidsLimit": 128,
            "Memory": 268435456,
            "NanoCpus": 1000000000,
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

    def test_rejects_non_mapping_compose_config(self):
        with self.assertRaises(ValueError):
            validate_compose_config([])

    def test_rejects_non_mapping_service(self):
        with self.assertRaises(ValueError):
            validate_compose_config({"services": {"lab": []}})

    def test_rejects_malformed_port_mapping(self):
        cfg = config()
        cfg["services"]["lab"]["ports"] = ["127.0.0.1:8080:8080"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_non_numeric_cpu_limit_cleanly(self):
        cfg = config()
        cfg["services"]["lab"]["cpus"] = "unlimited"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_host_network_case_insensitively(self):
        cfg = config()
        cfg["services"]["lab"]["network_mode"] = "HOST"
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

    def test_rejects_host_ipc_namespace(self):
        cfg = config()
        cfg["services"]["lab"]["ipc"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_host_uts_namespace(self):
        cfg = config()
        cfg["services"]["lab"]["uts"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_host_user_namespace(self):
        cfg = config()
        cfg["services"]["lab"]["userns_mode"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_host_cgroup_namespace(self):
        cfg = config()
        cfg["services"]["lab"]["cgroupns"] = "host"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_device_cgroup_rules(self):
        cfg = config()
        cfg["services"]["lab"]["device_cgroup_rules"] = ["c 1:3 rwm"]
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_gpu_requests(self):
        cfg = config()
        cfg["services"]["lab"]["gpus"] = "all"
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

    def test_rejects_unbounded_pid_limit(self):
        cfg = config()
        cfg["services"]["lab"]["pids_limit"] = 0
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_excessive_memory_limit(self):
        cfg = config()
        cfg["services"]["lab"]["mem_limit"] = "1g"
        with self.assertRaises(ValueError):
            validate_compose_config(cfg)

    def test_rejects_unbounded_cpu_limit(self):
        cfg = config()
        cfg["services"]["lab"]["cpus"] = 0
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

    def test_runtime_rejects_host_pid_namespace(self):
        data = runtime_inspect()
        data["HostConfig"]["PidMode"] = "host"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_host_ipc_namespace(self):
        data = runtime_inspect()
        data["HostConfig"]["IpcMode"] = "host"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_host_uts_namespace(self):
        data = runtime_inspect()
        data["HostConfig"]["UTSMode"] = "host"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_host_user_namespace(self):
        data = runtime_inspect()
        data["HostConfig"]["UsernsMode"] = "host"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_host_cgroup_namespace(self):
        data = runtime_inspect()
        data["HostConfig"]["CgroupnsMode"] = "host"
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_device_passthrough(self):
        data = runtime_inspect()
        data["HostConfig"]["Devices"] = [{"PathOnHost": "/dev/example"}]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_gpu_requests(self):
        data = runtime_inspect()
        data["HostConfig"]["DeviceRequests"] = [{"Driver": "nvidia"}]
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_wrong_pid_limit(self):
        data = runtime_inspect()
        data["HostConfig"]["PidsLimit"] = 0
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_wrong_memory_limit(self):
        data = runtime_inspect()
        data["HostConfig"]["Memory"] = 0
        with self.assertRaises(ValueError):
            validate_runtime_inspect(data)

    def test_runtime_rejects_wrong_cpu_limit(self):
        data = runtime_inspect()
        data["HostConfig"]["NanoCpus"] = 0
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


if __name__ == "__main__":
    unittest.main()
