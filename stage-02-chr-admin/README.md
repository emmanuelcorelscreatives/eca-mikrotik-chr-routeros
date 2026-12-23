# Stage 2 Finale — Deploying CHR & RouterOS v7 Administration

**Course:** MikroTik CHR & RouterOS: From Basics to Advanced Networking  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)  
**Target Platform:** MikroTik RouterOS v7 (tested on CHR 7.25.3)

## What Is Inside This Folder
- `stage02_chr_admin_cheatsheet.pdf` — 1-page printable Stage 2 reference cheat sheet covering CHR deployment, WinBox/WebFig/SSH/Serial access, Safe Mode, packages & RouterBOOT, encrypted `.backup` vs `.rsc` exports, RBAC, NTP, remote syslog, and `/ip/cloud` DDNS.
- `lab_syslog_listener.py` — Lightweight UDP syslog collector (default port `5140`) used in Lesson 10 to verify live remote logging from a MikroTik CHR VM.
- `challenge/` — Stage 2 Capstone Mini-Challenge: take a broken, unhardened RouterOS v7 CHR baseline and apply all five Stage 2 administrative shields.
- `solution/` — Complete working RouterOS v7 `.rsc` solution and automated verification script (`verify_stage02.py`) tested against live CHR 7.25.3.

## Quick Start
1. Review `challenge/README.md` and import `challenge/broken_baseline.rsc` onto your lab CHR.
2. Solve every objective on your own before checking `solution/stage02_hardened.rsc`.
3. Run `python3 solution/verify_stage02.py` (or inspect each `print` check manually) to verify 100% pass.
