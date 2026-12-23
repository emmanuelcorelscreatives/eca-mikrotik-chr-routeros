# Stage 3 Capstone Challenge — Fix the Broken Campus Core

**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## The Scenario
You inherited a three-switch MikroTik campus (`core-1`, `core-2`, `acc-1`) plus a floor workstation (`host-a`):
- `core-1` `ether2,ether3` <-> `core-2` `ether2,ether3` (dual inter-core links)
- `core-1` `ether4` <-> `acc-1` `ether2` (primary floor uplink)
- `core-2` `ether4` <-> `acc-1` `ether3` (backup floor uplink)
- `acc-1` `ether4` <-> `host-a` `ether2` (floor workstation access port)

Right now, three silent disasters are active in the `broken_campus_*.rsc` baseline:
1. **Root Bridge Hijack:** All three switches left `priority=0x8000`, and `acc-1` has the lowest MAC (`02:00:00:15:00:01`) — so the cheap floor switch became the RSTP Root Bridge!
2. **Blocked Inter-Core Links:** `ether2` and `ether3` between `core-1` and `core-2` are raw bridge ports, so RSTP blocks them instead of aggregating bandwidth.
3. **Zero Layer 2 Security:** `dhcp-snooping=no`, `igmp-snooping=no`, no trusted uplink boundaries, no `horizon=1` port isolation, and no `edge=yes` / `bpdu-guard=yes` on `acc-1` `ether4`.

## Your 5 Objectives
1. Remove raw `ether2`/`ether3` bridge ports on `core-1` and `core-2`, bundle them into an active-active `802.3ad` LACP bond named `bond-core` (`lacp-rate=1sec`, `transmit-hash-policy=layer-2-and-3`), and add `bond-core` to `br-campus` with `trusted=yes`.
2. Enforce deterministic RSTP Root hierarchy: `core-1` `priority=0x1000`, `core-2` `priority=0x2000`, `acc-1` `priority=0x8000`.
3. Enable `dhcp-snooping=yes` and `igmp-snooping=yes` on `br-campus` across all three switches (plus `multicast-querier=yes` on `core-1`).
4. Mark inter-switch uplinks `trusted=yes` (`core-1` `ether4`, `core-2` `ether4`, `acc-1` `ether2` & `ether3`) and harden `acc-1` `ether4` with `trusted=no horizon=1 edge=yes bpdu-guard=yes`.
5. Prove resilience: verify `host-a` receives a `10.15.0.x` DHCP lease from `10.15.0.1`, disable `acc-1` `ether2`, confirm `ether3` promotes to `root-port` and `host-a` pings `10.15.0.1` with `0%` loss, then re-enable `ether2` and run `python3 solution/verify_stage03.py`.
