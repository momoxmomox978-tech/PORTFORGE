# PORTFORGE project structure

This guide explains where project files belong and how to keep the repository maintainable.

## Runtime

- `portforge.py`: command-line entry point for Compose policy checks, startup, health, status, logs, shutdown, and runtime isolation verification.
- `portforge/app.py`: the local training API and its intentionally vulnerable and defensive teaching routes.
- `Dockerfile`: builds the minimal application image.
- `docker-compose.yml`: defines the single local lab service and its isolation settings.
- `.dockerignore`: keeps irrelevant local files out of the container build context.

## Quality checks

- `tests/test_api_behavior.py`: HTTP behavior and response regression tests.
- `tests/test_api_security.py`: defensive authorization, input validation, security headers, and audit-log tests.
- `tests/test_compose_policy.py`: expected Compose and Docker runtime isolation policy.
- `tests/test_source_policy.py`: source and container configuration invariants.
- `.github/workflows/tests.yml`: CI pipeline for compilation, Python tests, Compose policy, image build, and Docker runtime smoke test.

## Documentation

- `README.md`: project overview and quick start.
- `CHANGELOG.md`: version history and evidence-based verification scores.
- `CONTRIBUTING.md`: contribution workflow.
- `SECURITY.md`: responsible security reporting.
- `SUPPORT.md`: community support and project sustainability.
- `docs/LEARNING-PATH.md`: guided defensive learning path.
- `docs/ECOSYSTEM.md`: independent learning resources and tools.
- `docs/PROJECT-STRUCTURE.md`: this file map.

## Maintenance rules

1. Keep runtime code in `portforge/` and the CLI entry point at the repository root so existing commands remain compatible.
2. Add regression tests under `tests/` for every behavior or policy change.
3. Keep learning and maintenance documents under `docs/`; retain the root README and changelog as the project entry points.
4. Never commit local secrets, private logs, generated environments, or Docker runtime state.
5. Do not call a version stable based only on a successful build. Require the complete verification pipeline and record its evidence.
6. Keep the training service bound to loopback only; do not publish it to public or shared networks.

The current application baseline is v1.0.6. Versions v1.0.7 and v1.0.8 are documentation-only updates.
