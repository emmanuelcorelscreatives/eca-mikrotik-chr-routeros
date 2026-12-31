# Lesson 32 — RouterOS v7 Routing Tables, Rules & Policy-Based Routing

**Stage 7:** Static Routing, VRF, Policy Routing & Multi-WAN Resilience  
**Platform:** MikroTik CHR 7.25.3 (3-node QEMU lab: `gw-a`, `core-rtr`, `gw-b`)

## Lab Topology

```
  [gw-a / ISP-A]  10.32.12.2/30 <---> 10.32.12.1/30  [core-rtr]  10.32.13.1/30 <---> 10.32.13.2/30  [gw-b / ISP-B]
  bridge-inet: 198.51.100.10/24                       bridge-corp:  10.32.10.1/24 (main -> ISP-A)    bridge-inet: 198.51.100.10/24
  bridge-inet: 203.0.113.10/24                        bridge-guest: 10.32.20.1/24 (to-isp-b -> ISP-B) bridge-inet: 203.0.113.10/24
  bridge-branch: 10.32.50.10/24 (main only)
```

## What You Build & Verify

1. **Failure-First (`fib` Flag Trap):** Attempt to add a route before declaring `/routing/table`, then create `to-isp-b` without `fib` and observe why `/routing/rule` rejects it until `fib` is enabled.
2. **Source-Based PBR (`/routing/rule`):** Steer `10.32.20.0/24` (Guest) out ISP-B (`10.32.13.2`) while `10.32.10.0/24` (Corp) stays on ISP-A (`10.32.12.2`), verified via gateway ICMP counters.
3. **Rule Order & `lookup` vs `lookup-only-in-table`:** Trigger and fix the internal-subnet routing loop (`10.32.50.10`) with a top-of-list `main` rule, then disable `ether3` to compare strict isolation (`lookup-only-in-table`) against automatic failover (`lookup`).
4. **Firewall Mangle PBR:** Build 2-step `mark-connection` + `mark-routing` rules (`chain=output` for router-originated tests, `chain=prerouting` for forwarded LAN TCP 80/443).
5. **FastTrack Safety:** Guard `fasttrack-connection` with `connection-mark=no-mark` so policy-routed flows stay in the mangle path.

## Files

- `core_rtr_lesson32.rsc` — Clean RouterOS v7 configuration script for `core-rtr`
- `lablib32.py` — 3-node QEMU CHR 7.25.3 lab launcher & base topology builder
- `run_gt32.py` — End-to-end ground-truth verification harness
