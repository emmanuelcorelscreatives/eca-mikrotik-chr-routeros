# Stage 1 Finale Solution

## Root Causes & Fixes
1. **Site-A-HQ-Core (`CRS326-24G-2S+` -> `CCR2004-16G-2S+`):**
   - A **CRS (Cloud Router Switch)** uses a dedicated hardware switch chip for wire-speed Layer 2 switching, but its modest CPU tops out around ~260 Mbps under 25 stateful IP filter rules. Asking it to route 1,800 Mbps pegs the CPU at 100% (6.9x overloaded).
   - Replacing it with a **CCR2004-16G-2S+** (Cloud Core Router with RouterOS Level 6 included) delivers up to ~6,400 Mbps realistic L3 routed throughput (~28% CPU at 1,800 Mbps).
2. **Site-B-Cloud-VPN (`CHR Free` -> `CHR P1`):**
   - Every RouterOS feature (WireGuard, BGP, Firewall) is 100% unlocked on **CHR Free**, but CHR Free caps every interface at **1 Mbps** — throttling 99.88% of an 850 Mbps link.
   - Upgrading to a perpetual **CHR P1** license (~$45) raises the cap to **1 Gbps (1,000 Mbps) per interface**, cleanly supporting 850 Mbps without overspending on P10 ($95).
3. **Site-C-Access-Floor (`CRS326-24G-2S+` — Keep As-Is!):**
   - Pure Layer 2 switching (14 Gbps local) is the exact sweet spot of the CRS switch chip (~6% CPU).

## Verify
```bash
bash verify_solution.sh
```
