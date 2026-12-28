# PORTFORGE — Intermediate Local Security Lab

**Version:** v1.0.4 · **Official Telegram:** [VulnForge Official](https://t.me/VulnForge_Official)

**One Port. One Target. One Flag.**

PORTFORGE is an open-source Docker learning lab for practicing application security against a deliberately vulnerable toy API running locally. It is independent of VulnForge.

> **Status:** Development build. CI validates Python behavior, Compose policy, and image build. A real Docker runtime smoke test is still required on a machine with Docker installed.

## Features
- Exactly one published TCP port: `127.0.0.1:8080`.
- Intermediate BOLA/IDOR challenge with vulnerable and defensive routes.
- Health endpoint, version reporting, and runtime verifier for actual Docker port binding and isolation settings.
- Non-root container, read-only root filesystem, dropped capabilities, no-new-privileges.
- Defensive HTTP response headers and strict record-ID validation.
- Structured privacy-conscious API event logs (route category, method, status, timestamp only).
- Automated API, Compose-policy, and runtime-inspection regression tests.

## Requirements
Python 3.10+ and Docker Engine/Desktop with Docker Compose plugin.

## Start
```bash
git clone https://github.com/momoxmomox978-tech/PORTFORGE.git
cd PORTFORGE
python portforge.py check
python portforge.py up
```
Open `http://127.0.0.1:8080`. The `up` command checks the Compose policy, starts the lab, verifies the actual Docker port binding and runtime isolation settings, and checks local health.

## Commands
```bash
python portforge.py check
python portforge.py up
python portforge.py verify
python portforge.py health
python portforge.py status
python portforge.py logs
python portforge.py down
```

## Challenge: broken object-level authorization
- `/api/records/<id>` is the intentionally vulnerable teaching route.
- `/secure/records/<id>` demonstrates a per-record ownership check.
- `/health` reports local service status and version.
- `/` returns lab metadata and the current version.

The `X-Lab-User` header is a toy identity, not authentication. Never use it in production. Real applications must derive identity from a trusted authenticated session and enforce authorization for every object.

## Privacy-conscious event logs
Each API response emits one JSON event with a timestamp, HTTP method, route category, and status code. Logs intentionally exclude client addresses, identity headers, raw paths, query strings, record IDs, and response bodies. These logs are for local learning and are not a production audit system.

## Single-port and isolation policy
The only host publication is `127.0.0.1:8080 -> container:8080/tcp`. Startup rejects extra services, ports, public binds, host networking, privileged mode, and host volume mounts. The runtime verifier independently checks the running container's read-only root filesystem, dropped capabilities, no-new-privileges setting, absence of host mounts, and loopback-only port binding.

## Official Telegram channel
Official channel: https://t.me/VulnForge_Official

This is the only Telegram channel officially announced by the project owner. Any other channel not explicitly announced by the project owner is unofficial and may be fake. Please verify announcements through this official channel.

## Tests
```bash
python -m compileall -q portforge.py portforge tests
python -m unittest discover -s tests -v
```

## Open source and safety
MIT licensed. See [LICENSE](LICENSE), [CONTRIBUTING.md](CONTRIBUTING.md), and [SECURITY.md](SECURITY.md). Use this deliberately vulnerable lab only on your own machine. Never expose it to the internet or shared networks.

## Support the project
PORTFORGE is an independent open-source project maintained by its developer. Your support helps keep development moving:
- Follow the [official Telegram channel](https://t.me/VulnForge_Official) for updates and announcements.
- Star the [GitHub repository](https://github.com/momoxmomox978-tech/PORTFORGE) and share the project with people interested in safe, local cybersecurity learning.
- Report bugs, suggest improvements, and contribute code or documentation through GitHub.

Every follow, share, useful report, and contribution is appreciated. Thank you for helping this project continue to grow.
