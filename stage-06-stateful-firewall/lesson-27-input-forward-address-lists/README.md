# Lesson 27: Building Production Input & Forward Chains with Address Lists

Stage 6 for **MikroTik CHR & RouterOS: From Basics to Advanced Networking** by **Emmanuel Corels** (**Emmanuel Corels Academy**).

## 3-Node CHR 7.25.3 Lab Topology

| Node | Role | Interfaces & Addressing |
|---|---|---|
| `lan-client` | Internal LAN host | `ether2`: `10.60.10.10/24` (ops admin) and `10.60.10.50/24` (regular user), gateway `10.60.10.1` |
| `edge-fw` | Perimeter firewall | `ether1`: MGMT (QEMU management), `ether2` (WAN): `203.0.113.2/30`, `ether3` (LAN): `10.60.10.1/24` |
| `wan-host` | External host | `ether2`: `203.0.113.1/30`, `bridge-ext`: `198.51.100.80/32` (allowed) and `198.51.100.99/32` (blocked) |

## What You Prove Live
1. **Failure-first exposure:** with an empty filter table, wan-host pings edge-fw, fetches WebFig (HTTP 200), and pings LAN host `10.60.10.10`; regular user `10.60.10.50` also reaches WebFig.
2. **Interface Lists + Address Lists:** `WAN`, `LAN`, `MGMT` and `MGMT-ADMINS`, `LAN-SUBNETS`, `BLOCKED-HOSTS`.
3. **Production INPUT chain IN-01..IN-07:** admin `10.60.10.10` gets HTTP 200, regular user and WAN WebFig attempts are dropped and logged as `INPUT-DROP:`, WAN ICMP still succeeds.
4. **Production FORWARD chain FWD-01..FWD-07:** LAN to `198.51.100.80` succeeds, LAN to `198.51.100.99` is dropped by `EGRESS-BLOCK:`, unsolicited WAN to LAN is dropped by `FWD-DROP:`.
5. **Dynamic address list:** `timeout=5m` on `10.60.10.50` grants temporary WebFig access with zero rule edits, then verified in WebFig Filter Rules and Address Lists.

## Files
- `edge_fw_lesson27.rsc` — RouterOS v7 configuration for `edge-fw`
- `lablib27.py` & `run_gt27.py` — 3-node QEMU CHR lab runner and ground-truth capture
- `ground_truth_outputs.txt` — live command outputs captured before narration
