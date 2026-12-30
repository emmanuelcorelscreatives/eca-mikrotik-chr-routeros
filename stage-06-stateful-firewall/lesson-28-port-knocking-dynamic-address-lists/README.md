# Lesson 28: Port Knocking & Dynamic Address Lists

Stage 6 for **MikroTik CHR & RouterOS: From Basics to Advanced Networking** by **Emmanuel Corels** (**Emmanuel Corels Academy**).

## 3-Node CHR 7.25.3 Lab Topology

| Node | Role | Interfaces & Addressing |
|---|---|---|
| `wan-host` | Remote Admin & External Scanner | `ether2`: `203.0.113.1/30` (Remote Admin), `bridge-ext`: `198.51.100.10/32` (External Scanner) |
| `edge-fw` | Perimeter firewall | `ether1`: MGMT (QEMU management), `ether2` (WAN): `203.0.113.2/30`, `ether3` (LAN): `10.60.10.1/24` |
| `lan-client` | Internal LAN host | `ether2`: `10.60.10.10/24` (Admin) and `10.60.10.50/24` (User), gateway `10.60.10.1` |

## What You Prove Live
1. **Failure-first exposure:** with a wide-open WAN SSH rule (`NAIVE-OPEN-WAN-SSH`), repeated probes from scanner `198.51.100.10` are accepted every time with zero memory of abuse.
2. **Dynamic 3-stage SSH brute-force trap (highest stage first):** `SSH-STAGE-1` -> `SSH-STAGE-2` -> `SSH-STAGE-3` -> `SSH-BLACKLIST` (`address-list-timeout=1d`, `D` dynamic RAM entry). Attempt 4 bans the scanner for 24 hours; attempt 5 is dropped and logged as `SSH-BRUTE-DROP:`; filter stats prove the exact `4 -> 3 -> 2 -> 1 -> 1` staircase.
3. **Stealth 3-port knocking (`4101 -> 7202 -> 9303`):** 15-second stage timeouts, 15-minute `KNOCK-UNLOCKED` entry logged as `KNOCK-UNLOCK:`, and zero `accept` rules for the knock ports so probes fall through to silent drop (`WAN-INPUT-DROP:`).
4. **Live verification & WebFig audit:** no-knock silent drop, wrong-order (`7202 -> 9303`) empty list, correct-order live port 22 unlock, blacklisted scanner blocked from knocking, LAN admin (`10.60.10.10`) direct access, and live dynamic (`D`) countdown timers verified in WebFig Address Lists & Filter Rules.

## Files
- `edge_fw_lesson28.rsc` — RouterOS v7 brute-force ladder & stealth 3-port knocking configuration for `edge-fw`
- `lablib28.py` & `run_gt28.py` — 3-node QEMU CHR lab runner and ground-truth capture
- `ground_truth_outputs.txt` — live command outputs captured before narration
