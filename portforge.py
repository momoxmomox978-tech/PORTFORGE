#!/usr/bin/env python3
"""Safe lifecycle helper for the single-port PORTFORGE Docker lab."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
COMPOSE = ROOT / "docker-compose.yml"
EXPECTED_HOST = "127.0.0.1"
EXPECTED_PORT = "8080"


def run(args, capture=False):
    return subprocess.run(
        args, cwd=ROOT, check=True, text=True,
        stdout=subprocess.PIPE if capture else None
    )


def validate_compose():
    result = run(
        ["docker", "compose", "-f", str(COMPOSE), "config", "--format", "json"],
        capture=True
    )
    config = json.loads(result.stdout)
    services = config.get("services", {})
    if set(services) != {"lab"}:
        raise SystemExit("Policy check failed: exactly one lab service is required.")
    ports = services["lab"].get("ports", [])
    if len(ports) != 1:
        raise SystemExit("Policy check failed: exactly one published port is required.")
    item = ports[0]
    if (
        str(item.get("published")) != EXPECTED_PORT
        or str(item.get("target")) != EXPECTED_PORT
        or item.get("host_ip") != EXPECTED_HOST
        or item.get("protocol", "tcp") != "tcp"
    ):
        raise SystemExit("Policy check failed: expected TCP 127.0.0.1:8080 -> 8080.")
    if services["lab"].get("network_mode") == "host":
        raise SystemExit("Policy check failed: host networking is forbidden.")
    print("Policy OK: one TCP port, bound only to 127.0.0.1.")


def main():
    command = sys.argv[1] if len(sys.argv) > 1 else "help"
    try:
        if command == "check":
            validate_compose()
        elif command == "up":
            validate_compose()
            run(["docker", "compose", "-f", str(COMPOSE), "up", "--build", "-d"])
            print("Lab started at http://127.0.0.1:8080")
        elif command == "status":
            run(["docker", "compose", "-f", str(COMPOSE), "ps"])
        elif command == "logs":
            run(["docker", "compose", "-f", str(COMPOSE), "logs", "--tail", "80"])
        elif command == "down":
            run(["docker", "compose", "-f", str(COMPOSE), "down", "--remove-orphans"])
        else:
            print("Usage: python portforge.py {check|up|status|logs|down}")
    except FileNotFoundError:
        raise SystemExit("Docker CLI not found. Install Docker Desktop/Engine and Compose.")
    except subprocess.CalledProcessError as exc:
        raise SystemExit(f"Docker command failed with exit code {exc.returncode}.") from exc
    except json.JSONDecodeError as exc:
        raise SystemExit("Docker Compose returned invalid configuration JSON.") from exc


if __name__ == "__main__":
    main()
