# PORTFORGE version history

## Verification score methodology

The percentage shown here is a **verification-gate pass rate**, not a statistical probability that software is defect-free and not a security certification. The five gates are: Python compilation, automated Python tests, Docker Compose policy validation, container image build, and live Docker runtime smoke test. A gate counts as passed only when its recorded CI result is successful. Historical releases without enough recorded evidence are marked **N/A**, not assigned a guessed score.

## v1.0.8 — Documentation and community support update

**Status:** Documentation update — no application code, API behavior, or container configuration changed. It inherits the verified v1.0.6 application baseline.
**Verification score:** **100% inherited baseline** (all five application CI gates passed on the current main branch).

**Developer:** Anas Khashan

- Add a community support guide explaining non-financial ways to help PORTFORGE continue.
- Clarify that no official donation or payment method is currently published.
- Add a curated learning ecosystem page for independent training resources and defensive tools.
- Link the new guides from the main README.

**Verification:** Documentation links reviewed; latest main-branch CI passed all five application gates, including Docker runtime smoke testing.

## v1.0.7 — Documentation update

**Status:** Documentation update — no application code or container behavior changed. It inherits the verified v1.0.6 application baseline.
**Verification score:** **100% inherited baseline** (all five application CI gates passed on the current main branch).

**Developer:** Anas Khashan

- Add a structured learning path for the BOLA/IDOR exercise, including trusted identity, per-object authorization, defensive testing, privacy-conscious logging, and local-only safety boundaries.
- Link the learning path from the main README.

**Verification:** Documentation links and setup commands reviewed. No runtime code changed.

## v1.0.6 — Stable local educational release

**Status:** **STABLE** for the isolated local educational lab. Not intended for production or public-network deployment.
**Verification score:** **100% — 5/5 defined CI gates passed** on the latest main-branch workflow.

**Developer:** Anas Khashan

- Add server-generated `X-Request-ID` response headers and correlate them with structured API audit events.
- Return consistent JSON `405 Method Not Allowed` responses for unsupported methods.
- Keep the `Allow: GET` header limited to method-not-allowed responses.
- Return a bodyless `HEAD` response while retaining security headers and request correlation.
- Require exactly one `/tmp` tmpfs mount in Compose policy and runtime inspection.
- Expand API regression coverage for health and metadata, ownership checks, invalid IDs, query strings, response headers, unique request IDs, bodyless HEAD, unsupported methods, and unknown routes.
- Extend runtime regression tests for tmpfs policy and container isolation.
- Keep the lab bound to the single loopback-only published port `127.0.0.1:8080`.

**Verification:** GitHub Actions passed Python compilation, automated tests, Compose policy validation, container image build, and live Docker runtime smoke test on the current main branch. The v1.0.6 development branch also has successful CI runs, including recorded runtime verification. This stable label is limited to the local educational configuration; it is not a production-security certification.

## v1.0.5 — Previous stable release

**Status:** Stable for local educational use; superseded by v1.0.6.
**Verification score:** **80% — 4/5 historical gates recorded as passed**. The historical CI record did not include a live Docker runtime smoke test.

**Developer:** Anas Khashan

- Strengthen runtime verification of the non-root container user, unexpected mounts, and Docker port bindings.
- Improve health verification by checking the service identity and exact expected version.
- Improve handling and auditing of unsupported HTTP methods.
- Expand Compose policy checks for host namespaces and device passthrough.

**Verification:** The recorded GitHub Actions run passed Python compilation, unit tests, Compose policy validation, and container image build. It did not perform a live Docker runtime smoke test.

## v1.0.0–v1.0.4 — Earlier development history

**Status:** Historical development versions; individual stability is **not verified**.
**Verification score:** **N/A — insufficient per-version test evidence**.

Detailed per-version verification notes have not been reconstructed. Consult the repository tags and commit history for the available historical records.

---

## Where to follow versions

- [GitHub Releases](https://github.com/momoxmomox978-tech/PORTFORGE/releases) — published release announcements and downloadable source archives.
- [Git tags](https://github.com/momoxmomox978-tech/PORTFORGE/tags) — version tags.
- [Commit history](https://github.com/momoxmomox978-tech/PORTFORGE/commits) — development changes.
- [GitHub Actions](https://github.com/momoxmomox978-tech/PORTFORGE/actions) — automated build and test results.
- [Official Telegram announcements](https://t.me/VulnForge_Official) — project announcements.
