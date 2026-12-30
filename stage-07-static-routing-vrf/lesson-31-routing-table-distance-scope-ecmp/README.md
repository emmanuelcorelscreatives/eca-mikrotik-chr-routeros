# Lesson 31: Routing Table Anatomy: Administrative Distance, Scope & ECMP

Stage 7 opener for **MikroTik CHR & RouterOS: From Basics to Advanced Networking** by **Emmanuel Corels** (**Emmanuel Corels Academy**).

## 3-Node CHR 7.25.3 Lab Topology

| Node | Role | Interfaces & Addressing |
|---|---|---|
| `gw-a` | Upstream gateway A | `ether2`: `10.31.12.2/30`, `bridge-svc`: `198.51.100.10/24`, `lo-svc`: `172.16.31.1/32` and `203.0.113.1/24` |
| `core-rtr` | Router whose table we study | `bridge-lan`: `10.31.0.1/24`, `ether2`: `10.31.12.1/30` to gw-a, `ether3`: `10.31.13.1/30` to gw-b |
| `gw-b` | Upstream gateway B | `ether2`: `10.31.13.2/30`, `bridge-svc`: `198.51.100.10/24`, `lo-svc`: `172.16.31.1/32` and `203.0.113.1/24` |

The management DHCP client keeps its address but does not install a default route (`add-default-route=no`), so a missing route shows the real `no route` failure.

## What You Prove Live
1. **Failure-first:** with only connected routes, `/ping 198.51.100.10` answers `no route`.
2. **Connected, static, blackhole:** a static route shows `A s` with distance 1; a blackhole route has an empty gateway and the `B` flag in `/routing/route/print`.
3. **Administrative distance:** a backup at distance 2 stays inactive (shown as `s` without `A`) until the primary link fails; then the primary shows `I s` with an empty `immediate-gw` and the backup becomes `A s`.
4. **Scope and target-scope:** a recursive route via `172.16.31.1` stays `I s` while its `target-scope` is 10, and becomes active when `target-scope=30`.
5. **ECMP:** equal distance 1 marks both routes `A s+`, and output counters show traffic leaving through both ether2 and ether3.

## Files
- `core_rtr_lesson31.rsc` — RouterOS v7 configuration for `core-rtr`
- `lablib31.py` and `run_gt31.py` — 3-node QEMU CHR lab runner and ground-truth capture
- `ground_truth_outputs.txt` — real outputs captured from RouterOS 7.25.3
