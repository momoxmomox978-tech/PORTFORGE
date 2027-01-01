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


def run(args, capture=False):
    return subprocess.run(args, cwd=ROOT, check=True, text=True,
                          stdout=subprocess.PIPE if capture else None,
                          stderr=subprocess.PIPE if capture else None)


ALLOWED_COMPOSE_KEYS = {
    "build", "image", "healthcheck", "environment", "ports", "restart",
    "read_only", "tmpfs", "security_opt", "cap_drop", "container_name",
    "labels", "init", "stop_grace_period", "pids_limit", "mem_limit", "cpus",
}
ALLOWED_SECURITY_OPT = {"no-new-privileges:true", "no-new-privileges"}
ALLOWED_TMPFS_DESTINATIONS = {"/tmp", "/dev", "/dev/shm"}
DOCKER_METADATA_PATHS = {"/etc/hosts", "/etc/hostname", "/etc/resolv.conf"}


def validate_compose_config(config):
    """Allowlist-based policy check for the single-service lab compose file."""
    if not isinstance(config, dict):
        raise ValueError("compose config must be an object")
    services = config.get("services", {})
    if not isinstance(services, dict) or set(services) != {"lab"}:
        raise ValueError("exactly one service named 'lab' is required")
    service = services["lab"]
    if not isinstance(service, dict):
        raise ValueError("service definition must be an object")
    unknown = set(service) - ALLOWED_COMPOSE_KEYS
    if unknown:
        raise ValueError("unsupported compose keys: " + ", ".join(sorted(unknown)))
    if service.get("privileged", False) is not False:
        raise ValueError("privileged mode is forbidden")
    if service.get("network_mode") is not None:
        raise ValueError("network_mode is forbidden")
    for key in ("pid", "ipc", "uts", "userns_mode", "cgroupns", "runtime",
                "devices", "volumes", "volumes_from", "cap_add", "user",
                "extra_hosts", "sysctls", "device_cgroup_rules", "group_add",
                "security_opt_extra"):
        if service.get(key) not in (None, [], {}):
            raise ValueError(f"{key} is forbidden")
    ports = service.get("ports", [])
    if not isinstance(ports, list) or len(ports) != 1:
        raise ValueError("exactly one published port is required")
    item = ports[0]
    if not isinstance(item, dict):
        raise ValueError("port mapping must be an object")
    if (str(item.get("published")) != EXPECTED_PORT
            or str(item.get("target")) != EXPECTED_PORT
            or item.get("host_ip") != EXPECTED_HOST
            or item.get("protocol", "tcp") != "tcp"
            or item.get("mode", "ingress") != "ingress"):
        raise ValueError("expected TCP 127.0.0.1:8080 -> container:8080")
    if service.get("read_only") is not True:
        raise ValueError("container root filesystem must be read-only")
    if service.get("tmpfs") != ["/tmp"]:
        raise ValueError("exactly one /tmp tmpfs mount is required")
    cap_drop = service.get("cap_drop", [])
    if not isinstance(cap_drop, list) or "ALL" not in cap_drop:
        raise ValueError("all Linux capabilities must be dropped")
    security_opt = service.get("security_opt", [])
    if not isinstance(security_opt, list) or not security_opt:
        raise ValueError("no-new-privileges must be enabled")
    if any(opt not in ALLOWED_SECURITY_OPT for opt in security_opt):
        raise ValueError("unsupported security_opt entries")
    if "no-new-privileges:true" not in security_opt:
        raise ValueError("no-new-privileges must be enabled")
    return True


def validate_runtime_inspect(data):
    """Fail closed if the running container differs from the lab isolation policy."""
    if not isinstance(data, dict):
        raise ValueError("inspect payload must be an object")
    if data.get("State", {}).get("Running") is not True:
        raise ValueError("container is not running")
    host = data.get("HostConfig", {})
    if not isinstance(host, dict):
        raise ValueError("HostConfig must be an object")
    if host.get("Privileged") is not False:
        raise ValueError("container must not be privileged")
    if host.get("ReadonlyRootfs") is not True:
        raise ValueError("container root filesystem is not read-only")
    cap_drop = host.get("CapDrop") or []
    if not isinstance(cap_drop, list) or "ALL" not in cap_drop:
        raise ValueError("runtime did not drop all Linux capabilities")
    if host.get("CapAdd"):
        raise ValueError("runtime must not add Linux capabilities")
    security_opt = host.get("SecurityOpt") or []
    if not isinstance(security_opt, list) or any(opt not in ALLOWED_SECURITY_OPT for opt in security_opt):
        raise ValueError("runtime has unsupported security options")
    if "no-new-privileges:true" not in security_opt:
        raise ValueError("runtime no-new-privileges is not enabled")
    network_mode = host.get("NetworkMode") or ""
    if (not network_mode or network_mode in {"host", "none", "bridge", "default"}
            or network_mode.startswith("container:")):
        raise ValueError("runtime must use the dedicated compose network")
    for key in ("PidMode", "IpcMode", "UTSMode", "UsernsMode", "CgroupnsMode"):
        if host.get(key) not in (None, "", "private"):
            raise ValueError(f"runtime {key} must not be shared with the host")
    if host.get("Binds"):
        raise ValueError("runtime host bind mounts are forbidden")
    if host.get("Devices"):
        raise ValueError("runtime device passthrough is forbidden")
    if host.get("DeviceRequests"):
        raise ValueError("runtime device requests are forbidden")
    if host.get("Runtime") not in (None, "", "runc"):
        raise ValueError("runtime must be the default runc runtime")
    if host.get("DeviceCgroupRules"):
        raise ValueError("runtime device cgroup rules are forbidden")
    if host.get("ExtraHosts"):
        raise ValueError("runtime extra hosts are forbidden")
    if host.get("Sysctls"):
        raise ValueError("runtime sysctls are forbidden")
    if host.get("PublishAllPorts") is True:
        raise ValueError("runtime must not publish all ports")
    if host.get("VolumesFrom"):
        raise ValueError("runtime volumes_from is forbidden")
    if host.get("GroupAdd"):
        raise ValueError("runtime group_add is forbidden")
    user = str(data.get("Config", {}).get("User", "")).strip().lower()
    if not user or user in {"root", "0", "0:0", "root:root"}:
        raise ValueError("container must run as a non-root user")
    if user.split(":")[0] in {"root", "0"}:
        raise ValueError("container must run as a non-root user")
    mounts = data.get("Mounts", [])
    if not isinstance(mounts, list):
        raise ValueError("Mounts must be a list")
    tmpfs_mounts = [mount for mount in mounts if mount.get("Type") == "tmpfs"]
    tmpfs_destinations = {mount.get("Destination") for mount in tmpfs_mounts}
    tmpfs = host.get("Tmpfs")
    if tmpfs is not None:
        if not isinstance(tmpfs, dict) or set(tmpfs) != {"/tmp"}:
            raise ValueError("runtime HostConfig must contain only the /tmp tmpfs mount")
    elif "/tmp" not in tmpfs_destinations or not tmpfs_destinations.issubset(ALLOWED_TMPFS_DESTINATIONS):
        raise ValueError("runtime must include /tmp and no unexpected tmpfs mounts")
    if not tmpfs_destinations.issubset(ALLOWED_TMPFS_DESTINATIONS):
        raise ValueError("runtime contains an unexpected tmpfs mount")
    unexpected_mounts = [
        mount for mount in mounts
        if mount.get("Type") != "tmpfs"
        and not (
            mount.get("Type") == "bind"
            and mount.get("Destination") in DOCKER_METADATA_PATHS
            and mount.get("RW") is False
        )
    ]
    if unexpected_mounts:
        raise ValueError("runtime contains an unexpected host or writable mount")
    ports = data.get("NetworkSettings", {}).get("Ports", {})
    bindings = ports.get("8080/tcp", [])
    if not isinstance(bindings, list) or len(bindings) != 1:
        raise ValueError("expected exactly one published TCP binding")
    binding = bindings[0]
    if binding.get("HostIp") != EXPECTED_HOST or binding.get("HostPort") != EXPECTED_PORT:
        raise ValueError("published port is not loopback-only on 8080")
    if set(ports) != {"8080/tcp"}:
        raise ValueError("unexpected additional published container ports")
    host_bindings = host.get("PortBindings") or {}
    if set(host_bindings) != {"8080/tcp"}:
        raise ValueError("Docker HostConfig contains unexpected port bindings")
    for entry in host_bindings.get("8080/tcp") or []:
        if entry.get("HostIp") != EXPECTED_HOST or entry.get("HostPort") != EXPECTED_PORT:
            raise ValueError("HostConfig port binding is not loopback-only on 8080")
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
    text = result.stdout.strip()
    if text.startswith("["):
        rows = json.loads(text)
    else:
        rows = [json.loads(line) for line in text.splitlines() if line.strip()]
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
        detail = (exc.stderr or "").strip().splitlines()
        suffix = f" ({detail[-1]})" if detail else ""
        raise SystemExit(f"Docker command failed with exit code {exc.returncode}{suffix}.") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit("Docker returned invalid JSON.") from exc


if __name__ == "__main__":
    main()
