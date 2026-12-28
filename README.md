# PORTFORGE 1.0.1-dev — Intermediate Local Lab

**Official Telegram:** [VulnForge Official](https://t.me/VulnForge_Official) — the only channel officially announced by the project owner. Other unannounced channels are unofficial; verify announcements here.

**One Port. One Target. One Flag.**

PORTFORGE is a standalone, open-source cybersecurity learning project. It is separate from VulnForge and demonstrates broken object-level authorization in a deliberately small API running inside a local Docker container.

> **Status:** Development build. The source-level API tests run in CI. Run the Docker lab locally to verify container behavior before treating any build as a stable release.

## What's included

- Exactly one published TCP port: `127.0.0.1:8080`.
- One local Docker service, running as a non-root user.
- A deliberately vulnerable records route for the lesson.
- A paired defensive route demonstrating per-record ownership checks.
- A health endpoint and a Docker lifecycle helper.
- Automated API behavior and source-policy tests.
- MIT license, contribution guide, and security policy.

## Requirements

- Python 3.10+
- Docker Engine or Docker Desktop with Docker Compose plugin

## Install and run

```bash
git clone https://github.com/momoxmomox978-tech/PORTFORGE.git
cd PORTFORGE
python portforge.py check
python portforge.py up
```

Open `http://127.0.0.1:8080`. The root page describes the exercise. The only authorized target is this local container.

Useful commands:

```bash
python portforge.py status
python portforge.py logs
python portforge.py down
```

## Learning objective

The challenge demonstrates broken object-level authorization (BOLA/IDOR) in a toy records API:

- `/api/records/<id>` is intentionally vulnerable so learners can observe why an object identifier is not proof of permission.
- `/secure/records/<id>` is the defensive comparison. It checks the training owner identity for each requested record and returns `403` when the owner does not match.
- `/health` reports whether the local service is responding.

The `X-Lab-User` header is a teaching identity only, not real authentication. Do not reuse this toy pattern in production. Real applications must derive identity from a trusted authenticated session and enforce authorization server-side for every object.

The flag is a local training token, not a credential.

## Single-port policy

The Compose configuration publishes exactly:

```text
127.0.0.1:8080 -> container:8080/tcp
```

Before startup, `portforge.py check` inspects the rendered Compose configuration and refuses to start if the service or port policy differs. The tool does not scan other hosts, search other ports, or choose a different port automatically.

## Tests

Run source and API tests without Docker:

```bash
python -m compileall -q portforge.py portforge tests
python -m unittest discover -s tests -v
```

GitHub Actions runs these checks on pushes and pull requests.

## Open source

MIT licensed. See [LICENSE](LICENSE) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Safety

This deliberately vulnerable service is for the isolated local lab only. Keep it bound to loopback; never expose it to the internet or shared networks. Do not test systems outside this project or without explicit authorization. The project does not include public-network scanning, stealth, persistence, reverse shells, or credential collection.
