# PORTFORGE — Intermediate Local Security Lab

**Latest project update:** v1.0.8 (documentation and community update) · **Stable application baseline:** v1.0.6 · **[Version history](CHANGELOG.md)** · **[GitHub Releases](https://github.com/momoxmomox978-tech/PORTFORGE/releases)** · **[Git tags](https://github.com/momoxmomox978-tech/PORTFORGE/tags)** · **[Official Telegram](https://t.me/VulnForge_Official)**

**One Port. One Target. One Flag.**

PORTFORGE is an open-source Docker learning lab for practicing application security against a deliberately vulnerable toy API running locally. It is independent of VulnForge.

> **STATUS: STABLE LOCAL-EDUCATION BASELINE — v1.0.6.** The application baseline passed Python compilation, automated tests, Compose policy validation, container image build, and a live Docker runtime smoke test in GitHub Actions. This is not production-security certification.

**Developer:** Anas Khashan

## Version updates and announcements

Follow the [CHANGELOG](CHANGELOG.md) for the version-by-version history. Published releases and their source archives are listed on [GitHub Releases](https://github.com/momoxmomox978-tech/PORTFORGE/releases); version tags are listed separately under [GitHub Tags](https://github.com/momoxmomox978-tech/PORTFORGE/tags). Development commits and automated checks are available through [commit history](https://github.com/momoxmomox978-tech/PORTFORGE/commits) and [GitHub Actions](https://github.com/momoxmomox978-tech/PORTFORGE/actions).

## Current verified application baseline: 1.0.6

The application and container image remain at v1.0.6. Versions v1.0.7 and v1.0.8 are documentation/community updates and do not change runtime code. The latest main-branch CI run passed all five verification gates, including a live Docker runtime smoke test. See the verification score methodology in CHANGELOG.md.

## What's included in 1.0.6
- Adds a server-generated `X-Request-ID` response header to each JSON response and correlates it with the matching audit event.
- Explicitly returns JSON 405 responses for unsupported HTTP methods; the `Allow: GET` header is now limited to 405 responses.
- Runtime verification now requires exactly one `/tmp` tmpfs mount in both Compose configuration and Docker's inspected runtime settings.
- Adds the same request correlation ID to the matching structured audit event, making local troubleshooting easier.
- Keeps request IDs server-generated; caller-supplied identity and path data are not copied into audit events.
- Updates the API version, container image tag, runtime health check, and regression tests.
- Preserves the single loopback-only published port and existing container isolation policy.

## What's included from 1.0.5
- Response audit events are emitted even when a client disconnects during response-body delivery.
- Unsupported HTTP methods return consistent JSON 405 responses with security headers and an explicit GET-only Allow header.
- Runtime health verification checks the service identity and exact expected version.
- Runtime verification requires a non-root container user and rejects unexpected mounts.
- Runtime verification checks Docker's actual `HostConfig.PortBindings`.
- Compose policy rejects host namespaces and device passthrough.

## Learning path

A new [defensive BOLA learning path](docs/LEARNING-PATH.md) explains the exercise scope, the vulnerable and defensive examples, safe local setup, and practical remediation principles.

## Features
- Exactly one published TCP port: `127.0.0.1:8080`.
- Intermediate BOLA/IDOR challenge with vulnerable and defensive routes.
- Health endpoint, version reporting, and runtime verifier for actual Docker isolation settings.
- Non-root container, read-only root filesystem, dropped capabilities, no-new-privileges.
- Defensive HTTP response headers and strict record-ID validation.
- Structured privacy-conscious API event logs with request correlation IDs.

## Repository layout

The repository keeps runtime code, tests, and learning material separate:

- `portforge.py` — command-line lifecycle and Docker runtime verification.
- `portforge/app.py` — local training API.
- `tests/` — API behavior, security regression, Compose policy, and source-policy tests.
- `docs/` — learning path, ecosystem references, and project structure notes.
- `.github/workflows/` — automated verification pipeline.
- `Dockerfile` and `docker-compose.yml` — isolated local container definition.

See [docs/PROJECT-STRUCTURE.md](docs/PROJECT-STRUCTURE.md) for the file map and maintenance rules.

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
Each API response emits one JSON event with a timestamp, server-generated request ID, HTTP method, route category, and status code. Logs intentionally exclude client addresses, identity headers, raw paths, query strings, record IDs, and response bodies. These logs are for local learning and are not a production audit system.

## Single-port and isolation policy
The only host publication is `127.0.0.1:8080 -> container:8080/tcp`. Startup rejects extra services, ports, public binds, host networking, host namespaces, privileged mode, device passthrough, and host volume mounts. The runtime verifier independently checks the non-root user, read-only root filesystem, dropped capabilities, no-new-privileges setting, permitted tmpfs mount, and loopback-only port binding.

## Official Telegram channel
Official channel: https://t.me/VulnForge_Official

This is the only Telegram channel officially announced by the project owner. Any other channel not explicitly announced by the project owner is unofficial. Verify announcements through this official channel.

## Verification status

- Application baseline: **v1.0.6 — Stable for local educational use**.
- Latest main-branch CI: **passed** (compile, Python tests, Compose policy, image build, Docker runtime smoke test).
- Verification score: **100% of the five defined CI gates passed**. This is a test-gate result, not a probability of being bug-free.
- Versions v1.0.7 and v1.0.8 are documentation-only updates; no runtime code changed.

## Tests
```bash
python -m compileall -q portforge.py portforge tests
python -m unittest discover -s tests -v
```

## Open source and safety
MIT licensed. See [LICENSE](LICENSE), [CONTRIBUTING.md](CONTRIBUTING.md), and [SECURITY.md](SECURITY.md). Use this deliberately vulnerable lab only on your own machine. Never expose it to the internet or shared networks.


## Additional learning resources

See [the learning ecosystem guide](docs/ECOSYSTEM.md) for independent training applications and defensive tools. These resources are not bundled with PORTFORGE.

## Help PORTFORGE continue

PORTFORGE is an independent open-source learning project. Community support helps the developer maintain compatibility, review reports, improve documentation, fix defects, and prepare future releases.

You can help without making a payment:
- Star the [GitHub repository](https://github.com/momoxmomox978-tech/PORTFORGE) to help others discover it.
- Report reproducible bugs through [GitHub Issues](https://github.com/momoxmomox978-tech/PORTFORGE/issues).
- Improve guides, translations, examples, or tests through a contribution.
- Share the project with learners who will use it responsibly.
- Follow release announcements on the [official Telegram channel](https://t.me/VulnForge_Official).

There is currently no official donation or payment link listed here. Do not send money to accounts claiming to represent PORTFORGE unless the project owner publishes and verifies an official method.
