# PORTFORGE 1.0.0 — Intermediate Local Lab

**Official Telegram:** [VulnForge Official](https://t.me/VulnForge_Official) — the only channel officially announced by the project owner. Other unannounced channels are unofficial; verify announcements here.

**One Port. One Target. One Flag.**

PORTFORGE is a standalone, open-source cybersecurity training project. It is separate from VulnForge and is designed for intermediate learners using a deliberately flawed toy API inside a local Docker container.

> **Development status:** The first runnable lab implementation is on the `development/1.0.0` branch. It is not yet a stable release. The exercise is intentionally limited to this local container.

## What is included

- One Docker service and exactly one published TCP port.
- Host binding restricted to `127.0.0.1:8080`.
- A small HTTP records API demonstrating a broken access-control lesson.
- A local flag in the training record.
- A lifecycle helper that checks Docker Compose configuration before starting.
- Automated source-policy tests and GitHub Actions checks.
- MIT open-source license.

## Requirements

- Python 3.10 or newer.
- Docker Engine or Docker Desktop with the Docker Compose plugin.

## Run the lab

Clone this repository, then enter its directory:

```bash
git clone https://github.com/momoxmomox978-tech/PORTFORGE.git
cd PORTFORGE
git checkout development/1.0.0
```

Check the single-port policy before starting:

```bash
python portforge.py check
```

Start the local lab:

```bash
python portforge.py up
```

Open the lab at **http://127.0.0.1:8080**. The landing page describes the exercise and its scope. Work only with this local lab endpoint.

When finished:

```bash
python portforge.py status
python portforge.py down
```

## Challenge learning objective

The sample records API is intentionally missing per-record authorization. Compare the sample record with the neighboring training record identifier in this toy service, observe the access-control mistake, and identify how an application should enforce ownership checks on every record request.

The challenge flag is a local training token. It is not a credential and must never be reused elsewhere.

## Single-port guarantee

The Compose configuration publishes only:

```text
127.0.0.1:8080 -> container:8080/tcp
```

The helper checks the rendered Compose configuration and refuses to start if the service count, port count, host address, port number, or protocol differs from the expected policy. It never selects a different port automatically.

## Tests

Run the checks without starting Docker:

```bash
python -m compileall -q portforge.py portforge tests
python -m unittest discover -s tests -v
```

GitHub Actions runs these checks on pushes to the development branch and on pull requests to main.

## Open source

PORTFORGE is released under the MIT License. See [LICENSE](LICENSE) and [CONTRIBUTING.md](CONTRIBUTING.md).

## Safety

This is a deliberately vulnerable teaching service. Keep it on loopback, do not expose it to the internet or shared networks, and do not adapt the exercise to systems you do not own or have explicit permission to test. The project does not include public-network scanning, persistence, stealth, reverse shells, or credential collection.

## Project status

The initial implementation is under active development on `development/1.0.0`. Docker runtime behavior still needs to be exercised in a real Docker environment before a stable release is announced.

## Support the project
PORTFORGE is an independent open-source project maintained by its developer. Your support helps keep development moving:
- Follow the [official Telegram channel](https://t.me/VulnForge_Official) for updates and announcements.
- Star the [GitHub repository](https://github.com/momoxmomox978-tech/PORTFORGE) and share the project with people interested in safe, local cybersecurity learning.
- Report bugs, suggest improvements, and contribute code or documentation through GitHub.

Every follow, share, useful report, and contribution is appreciated. Thank you for helping this project continue to grow.
