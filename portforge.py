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
EXPECTED_VERSION = "1.0.6"
BASE_URL = "http://127.0.0.1:8080"

# Compose is intentionally fail-closed: new options must be reviewed before use.
SERVICE_KEYS = {
    "build", "image", "healthcheck", "environment", "ports", "restart",
    "read_only", "tmpfs", "security_opt", "cap_drop", "mem_limit",
    "cpus", "pids_limit", "networks",
}
BUILD_KEYS = {"context", "dockerfile"}
HEALTHCHECK_KEYS = {"test", "interval", "timeout", "retries", "start_period"}


def run(args, capture=False):
    return subprocess.run(
        args, cwd=ROOT, check=True, text=True,
        stdout=subprocess.PIPE if capture else None,
        stderr=subprocess.PIPE if capture else None,
    )


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def validate_compose_config(config):
    _require(isinstance(config, dict), "Compose config must be an object")
    services = config.get("services")
    _require(isinstance(services, dict) and set(services) == {"lab"},
             "exactly one service named 'lab' is required")
    service = services["lab"]
    _require(isinstance(service, dict), "lab service must be an object")
    unknown = set(service) - SERVICE_KEYS
    _require(not unknown, f"unsupported Compose service keys: {sorted(unknown)}")
    _require(service.get("privileged") is not True, "privileged mode is forbidden")
    build = service.get("build")
    _require(isinstance(build, dict) and set(build) <= BUILD_KEYS,
             "build must use only the approved local context and Dockerfile")
    _require(build.get("context") in {".", str(ROOT)}, "unexpected build context")
    _require(build.get("dockerfile", "Dockerfile") == "Dockerfile", "unexpected Dockerfile")
    _require(service.get("image") == f"portforge:{EXPECTED_VERSION}", "unexpected image tag")
    health = service.get("healthcheck")
    _require(isinstance(health, dict) and set(health) <= HEALTHCHECK_KEYS,
             "healthcheck is missing or contains unsupported options")
    _require(service.get("networks", {"default": None}) == {"default": None}, "only the default private Compose network is allowed")
    _require(service.get("restart") == "no", "automatic restart policy is not allowed")
    _require(service.get("read_only") is True, "container root filesystem must be read-only")
    _require(service.get("tmpfs") == ["/tmp"], "exactly one /tmp tmpfs mount is required")
    _require(service.get("cap_drop") == ["ALL"], "all Linux capabilities must be dropped")
    _require(service.get("security_opt") == ["no-new-privileges:true"],
             "only no-new-privileges:true is permitted")
    _require(not service.get("cap_add"), "adding Linux capabilities is forbidden")
    _require(not service.get("devices") and not service.get("device_cgroup_rules"),
             "device access is forbidden")
    _require(not service.get("volumes") and not service.get("volumes_from"),
             "host and container volume sharing are forbidden")
    _require(not service.get("extra_hosts") and not service.get("sysctls"),
             "extra hosts and sysctls are forbidden")
    _require(not service.get("runtime"), "custom runtimes are forbidden")
    _require(service.get("network_mode") in (None, "default"),
             "custom network modes are forbidden")
    for key in ("pid", "ipc", "uts", "userns_mode", "cgroupns"):
        _require(service.get(key) in (None, "private"), f"{key} host/container mode is forbidden")
    user = str(service.get("user", "")).strip().lower()
    if user:
        uid = user.split(":", 1)[0]
        _require(uid not in {"0", "root", ""}, "container must not run as root")
    ports = service.get("ports", [])
    _require(isinstance(ports, list) and len(ports) == 1, "exactly one published port is required")
    item = ports[0]
    _require(isinstance(item, dict), "port mapping must be an object")
    _require(str(item.get("published")) == EXPECTED_PORT
             and str(item.get("target")) == EXPECTED_PORT
             and item.get("host_ip") == EXPECTED_HOST
             and item.get("protocol", "tcp") == "tcp"
             and item.get("mode", "ingress") == "ingress",
             "expected TCP 127.0.0.1:8080 -> container:8080")
    _require(service.get("mem_limit") in {"128m", "134217728", 134217728},
             "memory limit must be 128 MiB")
    _require(float(service.get("cpus", 0)) == 0.5, "CPU limit must be 0.5")
    _require(int(service.get("pids_limit", 0)) == 64, "PID limit must be 64")
    return True


def validate_runtime_inspect(data):
    """Fail closed if the running container differs from the lab isolation policy."""
    _require(isinstance(data, dict), "inspect data must be an object")
    _require(data.get("State", {}).get("Running") is True, "container is not running")
    host = data.get("HostConfig", {})
    config = data.get("Config", {})
    _require(host.get("Privileged") is False, "container must not be privileged")
    _require(host.get("ReadonlyRootfs") is True, "container root filesystem is not read-only")
    _require(host.get("CapDrop") == ["ALL"], "runtime did not drop all capabilities")
    _require(not host.get("CapAdd"), "runtime added Linux capabilities")
    security = host.get("SecurityOpt") or []
    _require(security == ["no-new-privileges:true"], "unexpected runtime security options")
    for key in ("PidMode", "IpcMode", "UTSMode", "UsernsMode", "CgroupnsMode"):
        _require(host.get(key) in (None, "", "private"), f"runtime {key} is not private")
    network_mode = host.get("NetworkMode", "")
    _require(network_mode not in {"host"} and not str(network_mode).startswith("container:"),
             "host/container network sharing is forbidden")
    _require(not host.get("Devices") and not host.get("DeviceRequests"),
             "runtime device access is forbidden")
    _require(not host.get("Runtime") or host.get("Runtime") == "runc",
             "unexpected container runtime")
    _require(not host.get("Binds"), "runtime host bind mounts are forbidden")
    user = str(config.get("User", "")).strip().lower()
    uid = user.split(":", 1)[0] if user else ""
    _require(uid not in {"", "0", "root"}, "container must run as a non-root user")
    _require(user not in {"root:1000", "0:1000"}, "container must run as a non-root user")
    _require(host.get("Memory", 0) == 134217728, "runtime memory limit must be 128 MiB")
    _require(abs(float(host.get("NanoCpus", 0)) - 500000000) < 1,
             "runtime CPU limit must be 0.5")
    _require(host.get("PidsLimit") == 64, "runtime PID limit must be 64")
    tmpfs = host.get("Tmpfs") or {}
    _require(set(tmpfs) == {"/tmp"}, "runtime must contain only the /tmp tmpfs mount")
    mounts = data.get("Mounts", [])
    allowed_tmpfs = {"/tmp", "/dev", "/dev/shm"}
    tmpfs_destinations = {m.get("Destination") for m in mounts if m.get("Type") == "tmpfs"}
    _require(tmpfs_destinations.issubset(allowed_tmpfs), "unexpected tmpfs mount")
    allowed_metadata = {"/etc/hosts", "/etc/hostname", "/etc/resolv.conf"}
    for mount in mounts:
        if mount.get("Type") == "tmpfs":
            continue
        _require(mount.get("Type") == "bind"
                 and mount.get("Destination") in allowed_metadata
                 and mount.get("RW") is False,
                 "runtime contains an unexpected host or writable mount")
    ports = data.get("NetworkSettings", {}).get("Ports", {})
    bindings = ports.get("8080/tcp", [])
    _require(set(ports) == {"8080/tcp"} and len(bindings) == 1,
             "expected exactly one published TCP binding")
    binding = bindings[0]
    _require(binding.get("HostIp") == EXPECTED_HOST and binding.get("HostPort") == EXPECTED_PORT,
             "published port is not loopback-only on 8080")
    host_bindings = host.get("PortBindings") or {}
    _require(set(host_bindings) == {"8080/tcp"} and len(host_bindings["8080/tcp"]) == 1,
             "unexpected Docker HostConfig port bindings")
    hb = host_bindings["8080/tcp"][0]
    _require(hb.get("HostIp") == EXPECTED_HOST and hb.get("HostPort") == EXPECTED_PORT,
             "HostConfig port binding is not loopback-only")
    return True


def validate_compose():
    result = run(["docker", "compose", "-f", str(COMPOSE), "config", "--format", "json"], capture=True)
    try:
        validate_compose_config(json.loads(result.stdout))
    except (ValueError, json.JSONDecodeError) as exc:
        raise SystemExit(f"Policy check failed: {exc}") from exc
    print("Policy OK: hardened single-port lab configuration verified.")


def _parse_compose_ps(output):
    """Parse Compose process output as a JSON array, object, or JSON Lines."""
    output = output.strip()
    if not output:
        return []

    # Compose may emit a single JSON array or a single JSON object.
    try:
        parsed = json.loads(output)
    except json.JSONDecodeError:
        parsed = None
    else:
        if isinstance(parsed, list):
            _require(all(isinstance(row, dict) for row in parsed),
                     "Compose process output must contain JSON objects")
            return parsed
        if isinstance(parsed, dict):
            return [parsed]
        raise ValueError("Compose process output must be a JSON object or array")

    # JSON Lines contains one independent object on each non-empty line.
    rows = []
    for line_number, line in enumerate(output.splitlines(), start=1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"invalid Compose JSON on line {line_number}"
            ) from exc
        if not isinstance(row, dict):
            raise ValueError(
                f"Compose JSON line {line_number} must contain an object"
            )
        rows.append(row)
    return rows


def verify_runtime():
    result = run(["docker", "compose", "-f", str(COMPOSE), "ps", "--format", "json"], capture=True)
    rows = _parse_compose_ps(result.stdout)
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
    print("Runtime OK: non-root, resource limits, isolation, and loopback binding verified.")


def check_health(retries=10, delay=0.25):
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
        detail = (exc.stderr or exc.stdout or "").strip()
        message = f"Docker command failed with exit code {exc.returncode}."
        if detail:
            message += f"\n{detail[-2000:]}"
        raise SystemExit(message) from exc
    except json.JSONDecodeError as exc:
        raise SystemExit("Docker returned invalid JSON.") from exc


if __name__ == "__main__":
    main()
