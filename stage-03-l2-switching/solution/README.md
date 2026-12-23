# Stage 3 Solution — Resilient Multi-Switch Campus Core Architecture

**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## Included Solution Files
- `resilient_campus_core1.rsc` — Primary Core Switch (`priority=0x1000`, `bond-core` 802.3ad LACP, `dhcp-snooping=yes`, `igmp-snooping=yes`, `multicast-querier=yes`, trusted uplinks).
- `resilient_campus_core2.rsc` — Secondary Core Switch (`priority=0x2000`, `bond-core` 802.3ad LACP, `dhcp-snooping=yes`, `igmp-snooping=yes`, trusted uplinks).
- `resilient_campus_acc1.rsc` — Hardened Floor Access Switch (`priority=0x8000`, `ether2` primary / `ether3` alternate `trusted=yes`, `ether4` `trusted=no horizon=1 edge=yes bpdu-guard=yes`).
- `verify_stage03.py` — Live 8-check automated verifier against RouterOS 7.25.3 CHR.

## Run Automated Verification
```bash
python3 verify_stage03.py
```
