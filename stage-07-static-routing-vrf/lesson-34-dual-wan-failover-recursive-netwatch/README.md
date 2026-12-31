# Lesson 34 — Dual-WAN Failover with Recursive Routes & Netwatch (Stage 7)

**RouterOS Version:** CHR 7.25.3  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## 3-Router Lab Topology
- `edge-rtr` (CHR 7.25.3): `ether2` `10.34.10.2/30` (WAN1 -> `isp-a`), `ether3` `10.34.20.2/30` (WAN2 -> `isp-b`), `bridge-lan` `192.168.34.1/24`
- `isp-a` (WAN1 Primary): `ether2` `10.34.10.1/30`, Canary `203.0.113.1/32`, Netwatch Probe `203.0.113.11/32`, Shared App `198.51.100.10/32`
- `isp-b` (WAN2 Backup): `ether2` `10.34.20.1/30`, Canary `203.0.113.2/32`, Netwatch Probe `203.0.113.22/32`, Shared App `198.51.100.10/32`

## What You Prove Live
1. **Failure-First Naive `check-gateway=ping` Trap:** `10.34.10.1` stays pingable during an upstream ISP-A brownout, keeping `WAN1-Naive` Active (`As`) while `198.51.100.10` suffers 100% packet loss.
2. **Script-Free Recursive Failover:** Pinned `/32` canary routes (`scope=10 target-scope=10`) + recursive default routes (`target-scope=11 check-gateway=ping`) flip `WAN1-Recursive` to `Is` and promote `WAN2-Recursive` (`As`) automatically, then fail back on recovery.
3. **RouterOS v7 Netwatch (`type=icmp`) + Anti-Flap Blackhole Guard:** Pinned `203.0.113.11/32` via `10.34.10.1` paired with a `distance=254` `blackhole` fallback route prevents WAN2 probe leaks, while Netwatch monitors `thr-loss-percent=85%`, toggles route distance, and writes structured syslog alerts.

## Files Included
- `lablib34.py` — Boots and configures the 3-CHR QEMU lab
- `run_gt34.py` — Reproduces every Lesson 34 command end-to-end
- `ground_truth_outputs.txt` — Verified RouterOS 7.25.3 CLI outputs
- `edge_rtr_lesson34.rsc` — Final exported `edge-rtr` configuration
- `Lesson_34_Cheat_Sheet.pdf` — 1-page quick-reference PDF
