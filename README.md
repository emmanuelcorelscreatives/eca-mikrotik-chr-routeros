# MikroTik CHR & RouterOS: From Basics to Advanced Networking

Official hands-on lab repository for **MikroTik CHR & RouterOS: From Basics to Advanced Networking** by **Emmanuel Corels** (**Emmanuel Corels Academy**, www.emmanuelcorels.com).

## Course Structure

- **Stage 1 — Networking Fundamentals & MikroTik Ecosystem** (`stage-01-foundations/`)
  - `stage01_networking_foundations_cheatsheet.pdf` — Printable 1-page Stage 1 Quick Reference Cheat Sheet
  - `challenge/` — Stage 1 Finale Mini-Challenge: Diagnose & right-size a failing 3-site MikroTik RB/CRS/CCR/CHR deployment
  - `solution/` — Verified reference solution and automated pass/fail verification script

- **Stage 2 — Deploying CHR & RouterOS v7 Administration** (`stage-02-chr-admin/`)
  - `stage02_chr_admin_cheatsheet.pdf` — Printable 1-page Stage 2 Administration Cheat Sheet
  - `challenge/` — Stage 2 Capstone Mini-Challenge: Harden an unhardened RouterOS v7 CHR baseline
  - `solution/` — Hardened RouterOS v7 `.rsc` solution and `verify_stage02.py` automated verifier

- **Stage 3 — Layer 2 Switching, Resilience & Campus Security** (`stage-03-l2-switching/`)
  - `stage03_l2_switching_cheatsheet.pdf` — Printable 1-page Stage 3 Layer 2 & Campus Core Cheat Sheet
  - `challenge/` — Stage 3 Capstone Mini-Challenge: Repair a broken 3-switch campus (`core-1`, `core-2`, `acc-1`) with hijacked RSTP root, blocked inter-core links, and open access ports
  - `solution/` — Resilient Campus Core `.rsc` configs (`bond-core` 802.3ad LACP, deterministic RSTP root hierarchy, DHCP/IGMP Snooping, `horizon=1`, `bpdu-guard=yes`) and live 8-check verifier `verify_stage03.py`

*(Additional stages will be added serially as the course progresses.)*
