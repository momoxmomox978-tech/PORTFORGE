# PORTFORGE version history

## v1.0.8 — Documentation and community support update

**Status:** Documentation update — no application code, API behavior, or container configuration changed.

**Developer:** Anas Khashan

- Add a community support guide explaining non-financial ways to help PORTFORGE continue.
- Clarify that no official donation or payment method is currently published.
- Add a curated learning ecosystem page for independent training resources and defensive tools.
- Link the new guides from the main README.

**Verification:** Reviewed the new documentation links and checked that the guidance preserves the project's local-only and authorized-use boundaries. This is a documentation update, not a new application binary or security certification.


## v1.0.7 — Documentation update

**Status:** Documentation update — no application code or container behavior changed.

**Developer:** Anas Khashan

- Add a structured learning path for the BOLA/IDOR exercise, including trusted identity, per-object authorization, defensive testing, privacy-conscious logging, and local-only safety boundaries.
- Link the learning path from the main README so beginners can find the defensive explanation before running the lab.

**Verification:** Reviewed documentation links and checked that commands match the repository README. This is a documentation update, not a new application binary or security certification.

This file is the project's version-by-version change log. New entries are added as changes are verified and committed.

> **Current development status:** v1.0.6 is a verified development build. A successful local Docker runtime smoke test confirms this lab configuration; it is not production-security certification.

## v1.0.6 — Under testing

**Status: VERIFIED DEVELOPMENT BUILD — NOT STABLE.** The recorded checks support a verified development build only; this entry does not claim stable-release status or production readiness.

**Developer:** Anas Khashan

- Add server-generated `X-Request-ID` response headers and correlate them with structured API audit events.
- Return consistent JSON `405 Method Not Allowed` responses for unsupported methods.
- Keep the `Allow: GET` header limited to method-not-allowed responses.
- Return a bodyless `HEAD` response while retaining security headers and request correlation.
- Require exactly one `/tmp` tmpfs mount in Compose policy and runtime inspection.
- Expand API regression coverage for health and metadata, ownership checks, invalid IDs, query strings, response headers, unique request IDs, bodyless HEAD, unsupported methods, and unknown routes.
- Extend runtime regression tests for tmpfs policy and container isolation.
- Keep the lab bound to the single loopback-only published port `127.0.0.1:8080`.

**Verification:** Local verification passed 61 Python tests, Compose policy validation, Docker image build, runtime isolation inspection, and health checks for the v1.0.6 development branch.

## v1.0.5 — Stable release

**Status:** Stable release for the local educational lab.

**Developer:** Anas Khashan

- Strengthen runtime verification of the non-root container user, unexpected mounts, and Docker port bindings.
- Improve health verification by checking the service identity and exact expected version.
- Improve handling and auditing of unsupported HTTP methods.
- Expand Compose policy checks for host namespaces and device passthrough.

**Verification:** GitHub Actions run [#52383107934](https://github.com/momoxmomox978-tech/PORTFORGE/actions/runs/52383107934) passed Python compilation, unit tests, Compose policy validation, and container image build for commit `a7ede48254c054db0b7125a7f2524dd39ca44689`. This CI run did not perform a live Docker runtime smoke test. Stable here describes the v1.0.5 project release for local educational use; it is not a production-security certification.

## v1.0.0–v1.0.4

**Developer:** Anas Khashan (project history attribution; individual per-version notes are not reconstructed).

Earlier development versions. Their detailed, verified per-version change notes have not yet been reconstructed in this file. Consult the repository's [tags](https://github.com/momoxmomox978-tech/PORTFORGE/tags), [commit history](https://github.com/momoxmomox978-tech/PORTFORGE/commits/main), and [GitHub Releases](https://github.com/momoxmomox978-tech/PORTFORGE/releases) for available historical records.

---

## Where to follow versions

- [GitHub Releases](https://github.com/momoxmomox978-tech/PORTFORGE/releases) — published release announcements and downloadable source archives.
- [Git tags](https://github.com/momoxmomox978-tech/PORTFORGE/tags) — version tags.
- [Commit history](https://github.com/momoxmomox978-tech/PORTFORGE/commits) — development changes.
- [GitHub Actions](https://github.com/momoxmomox978-tech/PORTFORGE/actions) — automated build and test results.
- [Official Telegram announcements](https://t.me/VulnForge_Official) — project announcements. This is the Telegram channel announced by the project owner.
