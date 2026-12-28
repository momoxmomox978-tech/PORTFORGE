# Contributing to PORTFORGE

Thanks for helping improve this open-source training lab.

- Keep exercises inside project-owned local containers.
- Preserve the one-port policy: TCP 127.0.0.1:8080 only.
- Do not add public-target scanning, stealth, persistence, reverse shells, or credential collection.
- Add tests for every behavior change.
- Explain the defensive lesson and remediation for each challenge.

Run checks with:

```bash
python -m compileall -q portforge.py portforge tests
python -m unittest discover -s tests -v
```
