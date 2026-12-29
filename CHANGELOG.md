# PORTFORGE version history

This file is the project's version-by-version change log. New entries are added as changes are verified and committed.

> **Current development status:** v1.0.6 remains an experimental development build under verification. Do not infer a successful live Docker runtime test unless the exact commit has a passing runtime-smoke-test job.

## v1.0.6 — Under testing

**Status:** Experimental development build — verification in progress; not a stable release.

- Add server-generated `X-Request-ID` response headers and correlate them with structured API audit events.
- Return consistent JSON `405 Method Not Allowed` responses for unsupported methods.
- Keep the `Allow: GET` header limited to method-not-allowed responses.
- Return a bodyless `HEAD` response while retaining security headers and request correlation.
- Add the `/api/challenges` catalog with challenge IDs, titles, difficulty, learning objectives, and vulnerable/defensive route references.
- Advertise the challenge catalog in root metadata and classify catalog access separately in privacy-conscious audit events.
- Add regression tests for catalog content, metadata discovery, and audit classification.
- Require exactly one `/tmp` tmpfs mount in Compose policy and runtime inspection.
- Expand API regression coverage for health and metadata, ownership checks, invalid IDs, query strings, response headers, unique request IDs, bodyless HEAD, unsupported methods, and unknown routes.
- Extend runtime regression tests for tmpfs policy, host namespace rejection (PID, IPC, UTS, user, cgroup), and device/GPU passthrough rejection.
- Enforce resource ceilings of 128 processes, 256 MiB RAM, and 1 CPU in Compose and runtime inspection.
- Pin the Python base image to the 3.12.16 Alpine 3.25 patch tag.
- Extend source and policy tests for resource limits and Docker healthcheck configuration.
- Keep the lab bound to the single loopback-only published port `127.0.0.1:8080`.

**Verification:** GitHub Actions run [#149](https://github.com/momoxmomox978-tech/PORTFORGE/actions/runs/52410513661) passed for commit `c426aa8534e877479193123ae6a2fc0f5e328dc0`. The run completed Python compilation, the full unit-test suite, Compose policy validation, container image build, and the live Docker runtime smoke test. Earlier feature commits were also checked successfully in runs [#147](https://github.com/momoxmomox978-tech/PORTFORGE/actions/runs/52410486735) and [#148](https://github.com/momoxmomox978-tech/PORTFORGE/actions/runs/52410501588). This verifies the exact documented commit in CI; it does not make the experimental branch a stable release or a production-security certification.

## v1.0.5 — Stable release

**Status:** Stable release for the local educational lab.

- Strengthen runtime verification of the non-root container user, unexpected mounts, and Docker port bindings.
- Improve health verification by checking the service identity and exact expected version.
- Improve handling and auditing of unsupported HTTP methods.
- Expand Compose policy checks for host namespaces and device passthrough.

**Verification:** GitHub Actions run [#52383107934](https://github.com/momoxmomox978-tech/PORTFORGE/actions/runs/52383107934) passed Python compilation, unit tests, Compose policy validation, and container image build for commit `a7ede48254c054db0b7125a7f2524dd39ca44689`. This CI run did not perform a live Docker runtime smoke test. Stable here describes the v1.0.5 project release for local educational use; it is not a production-security certification.

## v1.0.0–v1.0.4

Earlier development versions. Their detailed, verified per-version change notes have not yet been reconstructed in this file. Consult the repository's [tags](https://github.com/momoxmomox978-tech/PORTFORGE/tags), [commit history](https://github.com/momoxmomox978-tech/PORTFORGE/commits/main), and [GitHub Releases](https://github.com/momoxmomox978-tech/PORTFORGE/releases) for available historical records.

---

## Where to follow versions

- [GitHub Releases](https://github.com/momoxmomox978-tech/PORTFORGE/releases) — published release announcements and downloadable source archives.
- [Git tags](https://github.com/momoxmomox978-tech/PORTFORGE/tags) — version tags.
- [Commit history](https://github.com/momoxmomox978-tech/PORTFORGE/commits) — development changes.
- [GitHub Actions](https://github.com/momoxmomox978-tech/PORTFORGE/actions) — automated build and test results.
- [Official Telegram announcements](https://t.me/VulnForge_Official) — project announcements. This is the Telegram channel announced by the project owner.
