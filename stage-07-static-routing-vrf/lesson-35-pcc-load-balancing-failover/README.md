# Lesson 35 — Stage 7 Finale: PCC Load Balancing & Failover

**Stage 7:** Static Routing, VRF, Policy Routing & Multi-WAN Resilience  
**Platform:** MikroTik CHR 7.25.3 (3-node QEMU lab: `isp-a`, `edge-rtr`, `isp-b` with isolated `vrf-lan-sim` clients)  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## Lab Topology

```
  [vrf-lan-sim on isp-b ether3] 192.168.35.10-.13/24
                |
         ether4 192.168.35.1/24
            [edge-rtr]
       ether2 /      \ ether3
  10.35.10.2/30      10.35.20.2/30
        |                  |
  10.35.10.1/30      10.35.20.1/30
     [isp-a]            [isp-b]
  Canary 203.0.113.1   Canary 203.0.113.2
  Apps   198.51.100.10/.20/.30/.40 (both ISPs)
```

## What You Build & Prove Live
1. **Failure-First (FastTrack vs. PCC Trap):** Leaving `action=fasttrack-connection` without `connection-mark=no-mark` lets FastTrack bypass mangle prerouting (24 packets), skewing the split (this lab run shows 10 packets on ISP-A and 6 on ISP-B, with FastTrack at 24 packets). Adding `connection-mark=no-mark` keeps the PCC routing marks, so both WANs carry traffic (FastTrack drops to 0). The exact split varies from run to run because PCC hashes each connection: the later mangle demo shows 8 packets on ISP-A and 8 on ISP-B.
2. **4-Stage RouterOS v7 PCC Mangle Pipeline:** Local WAN accepts -> inbound sticky marks -> `both-addresses:2/0` & `2/1` (`passthrough=yes`) -> `prerouting` + `output` `mark-routing` (`passthrough=no`) into `to-isp-a` and `to-isp-b` FIB tables.
3. **Cross-Backed Recursive Failover & Recovery:** Triggering an upstream `isp-a` brownout flips `PCC-A-Primary` to `Is` and `PCC-A-Failover-To-B` (`distance=2`) to `As`. All 8 LAN flows pass with **0% loss** (`ISP-A` = 0, `ISP-B` = 16) and re-balance automatically once `isp-a` recovers.
4. **Stage 7 Finale Challenge & Cheat Sheet:** Complete `../challenge/`, verify against `../solution/`, and keep `Lesson_35_Cheat_Sheet.pdf` / `../stage07_static_routing_vrf_pcc_cheatsheet.pdf` handy.

## Files
- `edge_rtr_lesson35.rsc` — Verified RouterOS v7.25.3 export
- `lablib35.py` & `run_gt35.py` — 3-node QEMU CHR lab runner and ground-truth verifier
- `ground_truth_outputs.txt` — Real captured CLI outputs from CHR 7.25.3
- `Lesson_35_Cheat_Sheet.pdf` — 1-page Stage 7 & PCC quick-reference PDF
