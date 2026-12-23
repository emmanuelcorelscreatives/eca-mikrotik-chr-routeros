# Stage 2 Capstone Solution

**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## Files
- `stage02_hardened.rsc` — Complete RouterOS v7 configuration applying identity, DNS, custom RBAC group & users, default `admin` disable, timezone + NTP client, remote syslog forwarding, and Cloud DDNS enable.
- `verify_stage02.py` — Automated verification script that boots a fresh CHR 7.25.3 overlay, applies `stage02_hardened.rsc`, runs the encrypted `.backup` + `.rsc` export checks, tests `audit-ro` permission denial, verifies remote UDP/5140 syslog delivery, and asserts every Stage 2 objective passes.

## Important Security Note
In real production environments, NEVER commit plaintext passwords inside `.rsc` files to Git. Replace the lab passwords in `stage02_hardened.rsc` before running on any shared network.
