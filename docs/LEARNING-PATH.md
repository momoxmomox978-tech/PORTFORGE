# PORTFORGE Learning Path

This guide explains how to approach the local PORTFORGE exercise responsibly. It is educational material, not a production security checklist.

## 1. Confirm the scope

- Use only the PORTFORGE container on the same machine.
- Keep the published service bound to `127.0.0.1:8080`.
- Do not change the bind address to expose the lab to a LAN or the internet.
- Do not point the exercise at third-party systems.

## 2. Understand the lesson

The sample API demonstrates broken object-level authorization (BOLA/IDOR): an application may identify a record correctly but fail to verify that the signed-in user is allowed to access that specific record.

The lab contains two conceptual paths:

- `/api/records/<id>`: intentionally vulnerable teaching example.
- `/secure/records/<id>`: defensive example that checks record ownership.

The `X-Lab-User` header is a toy identity supplied for the exercise. It is not authentication and must never be copied into a real application.

## 3. Learn the defensive design

For a real service:

1. Derive identity from a trusted, validated session or access token.
2. Check authorization for every object access, not just whether a user is logged in.
3. Prefer queries scoped to the authenticated user's permitted records.
4. Return minimal error information and avoid disclosing whether another user's record exists when that distinction is sensitive.
5. Add automated tests for both allowed and denied access.
6. Log security-relevant outcomes without recording credentials, tokens, raw request bodies, or unnecessary personal data.

## 4. Run local checks

From the repository root:

```bash
python portforge.py check
python -m compileall -q portforge.py portforge tests
python -m unittest discover -s tests -v
```

If Docker is installed and you intend to start the lab:

```bash
python portforge.py up
python portforge.py verify
python portforge.py down
```

The service is intended to remain local. Stop it when you finish.

## 5. Record what you learned

Write down:

- What authorization decision was missing?
- What should the server use as its trusted identity?
- Where should the object-level permission check happen?
- Which positive and negative tests would prevent a regression?

## Safety boundary

PORTFORGE is deliberately vulnerable and intended only for its isolated local training container. It is not a scanner, a production test suite, or a security certification. Never expose it to public or shared networks.
