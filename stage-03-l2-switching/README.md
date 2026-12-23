# Stage 3 Finale — Layer 2 Switching, Resilience & Campus Security

**Course:** MikroTik CHR & RouterOS: From Basics to Advanced Networking  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)  
**Target Platform:** MikroTik RouterOS v7 (tested live on CHR 7.25.3)

## What Is Inside This Folder
- `stage03_l2_switching_cheatsheet.pdf` — 1-page printable Stage 3 reference cheat sheet covering Bridges & MAC Tables (Lesson 11), RSTP/MSTP Loop Prevention (Lesson 12), 802.3ad LACP Bonding & CRS3xx/CRS5xx MLAG (Lesson 13), Layer 2 Security (Lesson 14), and the Resilient Multi-Switch Campus Core Architecture (Lesson 15).
- `challenge/` — Stage 3 Capstone Mini-Challenge: start from a broken 3-switch campus (`core-1`, `core-2`, `acc-1`) where the floor access switch hijacked the RSTP Root Bridge, inter-core dual links are blocked, and Layer 2 security is completely off.
- `solution/` — Complete working RouterOS v7 `.rsc` configurations for `core-1`, `core-2`, and `acc-1`, plus the live automated self-check script `verify_stage03.py`.

## Quick Start
1. Review `challenge/README.md` and inspect the three broken baseline configs in `challenge/`.
2. Apply all five Stage 3 architecture fixes on your own before checking `solution/`.
3. Run `python3 solution/verify_stage03.py` against your lab switches to confirm **8/8 PASS**.
