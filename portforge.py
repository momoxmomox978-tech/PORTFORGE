#!/usr/bin/env python3
"""PORTFORGE single-port Docker lab lifecycle and runtime verifier."""
import json
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
COMPOSE = ROOT / "docker-compose.yml"
EXPECTED_HOST = "127.0.0.1"
EXPECTED_PORT = "8080"
EXPECTED_VERSION = "1.0.5"
BASE_URL = "http://127.0.0.1:8080"


def run(args, capture=False):
    return subprocess.run(args, cwd=ROOT, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None)


def validate_compose_config(config):
    if not isinstance(config, dict):
        raise ValueError("Compose configuration must be a mapping")
    services = config.get("services", {})
    if not isinstance(services, dict) or set(services) != {"lab"}:
        raise ValueError("exactly one service named 'lab' is required")
    service = services["lab"]
    if not isinstance(service, dict):
        raise ValueError("lab service configuration must be a mapping")
    if service.get("privileged", False) or str(service.get("network_mode", "")).lower() == "host":
        raise ValueError("privileged mode and host networking are forbidden")
    forbidden_namespaces = ("pid", "ipc", "uts", "userns_mode", "cgroupns", "cgroup")
    if any(str(service.get(key, "")).lower() == "host" for key in forbidden_namespaces):
        raise ValueError("host namespaces and host cgroups are forbidden")
    if (service.get("devices") or service.get("device_cgroup_rules")
            or service.get("gpus") or service.get("volumes")):
        raise ValueError("devices, device rules, GPUs, and host volume mounts are forbidden")
    ports = service.get("ports", [])
    if not isinstance(ports, list) or len(ports) != 1 or not isinstance(ports[0], dict):
        raise ValueError("exactly one valid published port mapping is required")
    item = ports[0]
    if (str(item.get("published")) != EXPECTED_PORT
            or str(item.get("target")) != EXPECTED_PORT
            or item.get("host_ip") != EXPECTED_HOST
            or str(item.get("protocol", "tcp")).lower() != "tcp"):
        raise ValueError("expected TCP 127.0.0.1:8080 -> container:8080")
    if service.get("pids_limit") != 128:
        raise ValueError("container PID limit must be 128")
    if str(service.get("mem_limit", "")).lower() not in {"256m", "268435456"}:
        raise ValueError("container memory limit must be 256 MiB")
    try:
        cpu_limit = float(service.get("cpus", 0))
    except (TypeError, ValueError, OverflowError) as exc:
        raise ValueError("container CPU limit must be a valid number") from exc
    if cpu_limit != 1.0:
        raise ValueError("container CPU limit must be 1.0")
    if service.get("read_only") is not True:
        raise ValueError("container root filesystem must be read-only")
    if service.get("tmpfs") != ["/tmp"]:
        raise ValueError("exactly one /tmp tmpfs mount is required")
    if "ALL" not in service.get("cap_drop", []):
        raise ValueError("all Linux capabilities must be dropped")
    if "no-new-privileges:true" not in service.get("security_opt", []):
        raise ValueError("no-new-privileges must be enabled")
    return True


def validate_runtime_inspect(data):
    """Fail closed if the running container differs from the lab isolation policy."""
    if data.get("State", {}).get("Running") is not True:
        raise ValueError("container is not running")
    host = data.get("HostConfig", {})
    if host.get("Privileged") is not False:
        raise ValueError("container must not be privileged")
    if host.get("ReadonlyRootfs") is not True:
        raise ValueError("container root filesystem is not read-only")
    if host.get("PidsLimit") != 128:
        raise ValueError("runtime PID limit must be 128")
    if host.get("Memory") != 268435456:
        raise ValueError("runtime memory limit must be 256 MiB")
    if host.get("NanoCpus") != 1000000000:
        raise ValueError("runtime CPU limit must be 1.0")
    if "ALL" not in (host.get("CapDrop") or []):
        raise ValueError("runtime did not drop all Linux capabilities")
    if "no-new-privileges:true" not in (host.get("SecurityOpt") or []):
        raise ValueError("runtime no-new-privileges is not enabled")
    if host.get("NetworkMode") == "host":
        raise ValueError("runtime host networking is forbidden")
    namespace_fields = ("PidMode", "IpcMode", "UTSMode", "UsernsMode", "CgroupnsMode")
    if any(str(host.get(key, "")).lower() == "host" for key in namespace_fields):
        raise ValueError("runtime host namespaces and host cgroups are forbidden")
    if host.get("Devices") or host.get("DeviceRequests"):
        raise ValueError("runtime device passthrough and GPU requests are forbidden")
    if host.get("Binds"):
        raise ValueError("runtime host bind mounts are forbidden")
    user = str(data.get("Config", {}).get("User", "")).strip().lower()
    if not user or user in {"root", "0", "0:0", "root:root"}:
        raise ValueError("container must run as a non-root user")
    mounts = data.get("Mounts", [])
    tmpfs_mounts = [mount for mount in mounts if mount.get("Type") == "tmpfs"]
    tmpfs_destinations = {mount.get("Destination") for mount in tmpfs_mounts}
    allowed_tmpfs_destinations = {"/tmp", "/dev", "/dev/shm"}
    tmpfs = host.get("Tmpfs")
    if tmpfs is not None:
        if set(tmpfs) != {"/tmp"}:
            raise ValueError("runtime HostConfig must contain only the /tmp tmpfs mount")
    elif "/tmp" not in tmpfs_destinations or not tmpfs_destinations.issubset(allowed_tmpfs_destinations):
        raise ValueError("runtime must include /tmp and no unexpected tmpfs mounts")
    if not tmpfs_destinations.issubset(allowed_tmpfs_destinations):
        raise ValueError("runtime contains an unexpected tmpfs mount")
    docker_metadata_paths = {"/etc/hosts", "/etc/hostname", "/etc/resolv.conf"}
    unexpected_mounts = [
        mount for mount in mounts
        if mount.get("Type") != "tmpfs"
        and not (
            mount.get("Type") == "bind"
            and mount.get("Destination") in docker_metadata_paths
            and mount.get("RW") is False
        )
    ]
    if unexpected_mounts:
        raise ValueError("runtime contains an unexpected host or writable mount")
    ports = data.get("NetworkSettings", {}).get("Ports", {})
    bindings = ports.get("8080/tcp", [])
    if len(bindings) != 1:
        raise ValueError("expected exactly one published TCP binding")
    binding = bindings[0]
    if binding.get("HostIp") != EXPECTED_HOST or binding.get("HostPort") != EXPECTED_PORT:
        raise ValueError("published port is not loopback-only on 8080")
    if set(ports) != {"8080/tcp"}:
        raise ValueError("unexpected additional published container ports")
    host_bindings = host.get("PortBindings") or {}
    if set(host_bindings) != {"8080/tcp"}:
        raise ValueError("Docker HostConfig contains unexpected port bindings")
    return True


def validate_compose():
    result = run(["docker", "compose", "-f", str(COMPOSE),
                  "config", "--format", "json"], capture=True)
    try:
        validate_compose_config(json.loads(result.stdout))
    except (ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Policy check failed: {exc}") from exc
    print("Policy OK: one loopback TCP port; hardened container settings verified.")


def verify_runtime():
    result = run(["docker", "compose", "-f", str(COMPOSE), "ps", "--format", "json"],
                 capture=True)
    rows = [json.loads(line) for line in result.stdout.splitlines() if line.strip()]
    if len(rows) != 1 or rows[0].get("State", "").lower() != "running":
        raise SystemExit("Runtime check failed: expected exactly one running lab container.")
    container_id = rows[0].get("ID")
    if not container_id:
        raise SystemExit("Runtime check failed: Docker did not return a container ID.")
    inspected = run(["docker", "inspect", container_id], capture=True)
    data = json.loads(inspected.stdout)[0]
    try:
        validate_runtime_inspect(data)
    except ValueError as exc:
        raise SystemExit(f"Runtime check failed: {exc}") from exc
    print("Runtime OK: non-root user, isolation settings, and one loopback-only port verified.")


def check_health(retries=30, delay=0.5):
    if isinstance(retries, bool) or not isinstance(retries, int) or retries < 1:
        raise ValueError("health-check retries must be a positive integer")
    if isinstance(delay, bool) or not isinstance(delay, (int, float)) or delay < 0:
        raise ValueError("health-check delay must be a non-negative number")
    last_error = None
    for attempt in range(retries):
        try:
            with urlopen(BASE_URL + "/health", timeout=3) as response:
                payload = json.loads(response.read().decode("utf-8"))
                if (response.status != 200 or payload.get("status") != "ok"
                        or payload.get("service") != "portforge-lab"
                        or payload.get("version") != EXPECTED_VERSION):
                    raise RuntimeError("unexpected health response or version mismatch")
            print("Health OK: local PORTFORGE service is responding.")
            return
        except Exception as exc:
            last_error = exc
            if attempt + 1 < retries:
                time.sleep(delay)
    raise SystemExit(f"Health check failed: {last_error}")


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "help"
    try:
        if command == "check":
            validate_compose()
        elif command == "up":
            validate_compose()
            run(["docker", "compose", "-f", str(COMPOSE), "up", "--build", "-d"])
            verify_runtime()
            check_health()
        elif command == "verify":
            verify_runtime()
            check_health()
        elif command == "health":
            check_health()
        elif command == "status":
            run(["docker", "compose", "-f", str(COMPOSE), "ps"])
        elif command == "logs":
            run(["docker", "compose", "-f", str(COMPOSE), "logs", "--tail", "80"])
        elif command == "down":
            run(["docker", "compose", "-f", str(COMPOSE), "down", "--remove-orphans"])
        else:
            print("Usage: python portforge.py {check|up|verify|health|status|logs|down}")
    except FileNotFoundError:
        raise SystemExit("Docker CLI not found. Install Docker Engine/Desktop and Compose.")
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"Docker command failed with exit code {exc.returncode}.") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit("Docker returned invalid JSON.") from exc


if __name__ == "__main__":
    main()
