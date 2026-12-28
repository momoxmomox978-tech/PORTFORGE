# PORTFORGE 1.0.0 — Intermediate Lab

**One Port. One Target. One Flag.**

PORTFORGE is a standalone intermediate cybersecurity learning lab. It is a separate project from VulnForge and is intended for authorized, local-only practice using intentionally vulnerable Docker challenges.

> **Current status: Initial project setup.** The design and repository are published; the runnable lab engine and challenge are not complete yet.

## Core idea

The learner is given one authorized local service endpoint. They identify the service, analyze the challenge, complete a bounded exercise inside the lab, submit the flag, and review the defensive fix.

## Version 1.0.0 goals

- Intermediate-level guided challenges.
- Exactly one published TCP port per running challenge.
- Bind only to `127.0.0.1` — never expose the target on a public interface.
- Docker-based isolated target lifecycle.
- Service identification limited to the active lab endpoint.
- Flag submission and local progress tracking.
- Clear explanations and defensive remediation.
- Automated tests for port policy, target boundaries, flag validation, and cleanup.

## Planned layout

```text
PORTFORGE/
├── README.md
├── config/
│   └── lab.json
├── challenges/
│   └── intermediate-01/
│       ├── README.md
│       └── Dockerfile
├── portforge/
│   ├── __init__.py
│   ├── cli.py
│   ├── lab.py
│   ├── discovery.py
│   └── validator.py
└── tests/
    ├── test_single_port_policy.py
    └── test_lab_lifecycle.py
```

## Safety boundaries

- Only project-owned, intentionally vulnerable containers are in scope.
- Discovery is restricted to the active lab endpoint; no public IPs, arbitrary hosts, or network-range scanning.
- The single published port must bind to loopback (`127.0.0.1`).
- No host networking, reverse shells, persistence, stealth, evasion, or credential theft.
- The lab must stop and remove its container cleanly.
- If the configured port is occupied or Docker is unavailable, startup must fail clearly rather than silently opening another port.

## Planned learner flow

1. Start the isolated challenge.
2. Verify that exactly one loopback-only TCP port is published.
3. Identify the service on that authorized endpoint.
4. Analyze the challenge clues and documented weakness.
5. Complete the bounded exercise and retrieve the lab flag.
6. Submit the flag and read the remediation notes.

## Development

This repository is the independent home of PORTFORGE. Releases will be published here separately from VulnForge.

Contributions and issue reports are welcome. Please keep all testing within the local lab and systems you are explicitly authorized to assess.
