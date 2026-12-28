# PORTFORGE

### A local, Docker-powered application security training lab

**One Port. One Target. One Flag.**

[![Version](https://img.shields.io/badge/version-1.0.5-orange)](https://github.com/momoxmomox978-tech/PORTFORGE)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](LICENSE)
[![Environment](https://img.shields.io/badge/lab-local%20Docker-blue)](README.md)

PORTFORGE is an open-source learning environment for understanding application security through a deliberately vulnerable toy API. It runs locally in Docker and includes both an intentionally vulnerable BOLA/IDOR learning route and a defensive example.

> **Current status — v1.0.5 repair branch:** This is a development build, not a stable release. The repair branch strengthens Compose and runtime isolation checks and adds a Docker runtime smoke test to CI. Do not treat the branch as verified until its GitHub Actions workflow completes successfully.

---

## At a glance

| Item | Details |
|---|---|
| Project | PORTFORGE |
| Version baseline | 1.0.5 |
| Runtime | Docker Engine / Docker Desktop + Compose |
| Local address | `http://127.0.0.1:8080` |
| Published port | Loopback only — `127.0.0.1:8080` |
| Main learning topic | Broken Object-Level Authorization (BOLA/IDOR) |
| License | MIT |

## Learning features

- **BOLA/IDOR exercise:** compare an intentionally vulnerable record route with a defensive ownership-check example.
- **Local-only service:** the published port is bound to `127.0.0.1`, not a public interface.
- **Container hardening checks:** non-root execution, read-only root filesystem, dropped Linux capabilities, and no-new-privileges.
- **Runtime verification:** inspect Docker's actual port bindings, user, mounts, and isolation settings.
- **HTTP safeguards:** security response headers, strict record-ID validation, and consistent JSON handling for unsupported methods.
- **Privacy-conscious event logs:** record method, route category, status, and timestamp without logging identity headers, raw paths, query strings, record IDs, or response bodies.

## Requirements

- Python 3.10 or newer
- Docker Engine or Docker Desktop
- Docker Compose plugin

## Quick start

Clone the repository and start the local lab:

```bash
git clone https://github.com/momoxmomox978-tech/PORTFORGE.git
cd PORTFORGE
python portforge.py check
python portforge.py up
```

Then open **http://127.0.0.1:8080** in your browser.

The startup process checks the Compose policy, starts the service, verifies the configured Docker runtime isolation, and checks local health.

To stop the lab:

```bash
python portforge.py down
```

## Command reference

| Command | Purpose |
|---|---|
| `python portforge.py check` | Validate the Compose configuration and lab policy |
| `python portforge.py up` | Start the lab and run startup verification |
| `python portforge.py verify` | Check the running container's isolation settings |
| `python portforge.py health` | Check local service health |
| `python portforge.py status` | Show lab status |
| `python portforge.py logs` | View service logs |
| `python portforge.py down` | Stop the lab |

## Training routes

| Route | Purpose |
|---|---|
| `/api/records/<id>` | Deliberately vulnerable BOLA/IDOR demonstration |
| `/secure/records/<id>` | Defensive example with a per-record ownership check |
| `/health` | Local service health and version |
| `/` | Lab metadata and version |

The `X-Lab-User` header is a **simulated training identity only**. It is not authentication and must never be used as a real security control. Production applications should derive identity from a trusted authenticated session and enforce authorization for every requested object.

## Isolation and safety boundary

PORTFORGE is designed for a local, single-user training environment.

- The only intended host port publication is `127.0.0.1:8080 → container:8080/tcp`.
- Startup policy rejects extra services or ports, public binds, host networking, host namespaces, privileged mode, device passthrough, and host volume mounts.
- Runtime verification checks the actual container configuration, including the non-root user, read-only root filesystem, dropped capabilities, no-new-privileges, the permitted `/tmp` tmpfs mount, and loopback-only port binding.
- The vulnerable route exists only as a controlled teaching example inside this local lab.

**Never expose this deliberately vulnerable lab to the internet or shared networks.** Do not use it to test systems you do not own or have explicit permission to assess.

## Tests

Run the project checks from the repository root:

```bash
python -m compileall -q portforge.py portforge tests
python -m unittest discover -s tests -v
```

The repair branch also includes a Docker runtime smoke-test step in GitHub Actions. Its result must be checked in the Actions tab; this README does not claim that the workflow has passed.

## Contributing and security

- [Contributing guide](CONTRIBUTING.md)
- [Security policy](SECURITY.md)
- [MIT license](LICENSE)

Please report security concerns privately using the process described in `SECURITY.md`.

## Project updates

Official Telegram updates: [VulnForge Official](https://t.me/VulnForge_Official)

Check the repository and its GitHub Actions results for the current code and validation status.

---

**PORTFORGE — Learn the vulnerability. Understand the defense. Keep the practice local.**
