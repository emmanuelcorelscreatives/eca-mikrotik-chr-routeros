# Stage 2 Capstone Challenge — Hardening & Operations Readiness

**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## Scenario
Your team inherited a freshly booted MikroTik CHR (`chr-broken-01`) from `broken_baseline.rsc`. Before it can serve real traffic, it has five operational gaps:
1. **No off-box recovery:** Neither an encrypted `.backup` nor a readable `.rsc` export exists.
2. **Shared `admin` account:** Everyone logs in as default `admin` with zero least-privilege separation or subnet restrictions.
3. **Wrong clock & no NTP:** Clock is set to `manual` UTC with NTP client stopped.
4. **Volatile logs only:** Logs live only in RAM (`memory`) and vanish on reboot.
5. **Cloud DDNS unverified:** You need to check `/ip/cloud` and document whether this router supports DDNS (paid CHR / RouterBOARD) or runs on a CHR free license.

## Your Objectives
Apply all five fixes on your CHR 7.25.3 lab router (use **Safe Mode** `Ctrl+X` while modifying access settings!):
1. Set identity to `chr-edge-01` and DNS servers to `1.1.1.1,8.8.8.8`.
2. Create an AES-SHA256 encrypted backup named `edge01-stage2` with a strong password AND export a plain-text config `edge01-stage2.rsc`. Copy both off the router via `scp`.
3. Create custom group `ops-audit` (`policy=ssh,read,test,web,winbox`) and user `audit-ro` scoped to `address=10.0.2.0/24`. Verify `audit-ro` can read `/system/identity/print` but is denied `/system/identity/set`.
4. Create named full admin `corels-ops` (`group=full`, `address=10.0.2.0/24`), test login, and disable default `admin`.
5. Set time zone to `Africa/Lagos` (or your local IANA zone), enable `/system/ntp/client` with `time.cloudflare.com` and `pool.ntp.org`, configure `/system/logging/action/set remote remote=10.0.2.2 remote-port=5140`, and forward `account,info` and `system,info` topics to `remote`.
6. Check `/ip/cloud/print`, enable `ddns-enabled=yes`, and verify the exact status reported by your license tier.

## Verification
Compare your router state against `../solution/stage02_hardened.rsc` or run `python3 ../solution/verify_stage02.py`.
