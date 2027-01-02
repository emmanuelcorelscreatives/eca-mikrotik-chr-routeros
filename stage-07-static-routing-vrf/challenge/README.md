# Stage 7 Finale Challenge — Repair a Broken Multi-WAN PCC & Failover Office Router

## Scenario
You just inherited `edge-rtr` (`ether2` WAN1 `10.35.10.2/30` -> `isp-a`, `ether3` WAN2 `10.35.20.2/30` -> `isp-b`, `ether4` Office LAN `192.168.35.1/24`). The previous administrator tried to deploy dual-WAN PCC load balancing with recursive failover, but shipped **four classic RouterOS v7 bugs** in `challenge_edge_rtr_broken.rsc`:
1. Custom routing tables `to-isp-a` and `to-isp-b` were created **without the `fib` flag** (Lesson 32).
2. A **naive FastTrack rule** (`action=fasttrack-connection`) lacks `connection-mark=no-mark`, bypassing mangle prerouting and skewing PCC traffic (Lesson 35).
3. Recursive default routes use `target-scope=10` instead of `target-scope=11` against `scope=10` canaries, or lack `check-gateway=ping` (Lessons 31 & 34).
4. Per-ISP routing tables `to-isp-a` and `to-isp-b` have **no `distance=2` cross-ISP failover route**, so half of office sessions blackhole whenever either ISP goes dark upstream (Lesson 35).

## Requirements (Combining Lessons 31–35)
1. Enable `fib` on both `to-isp-a` and `to-isp-b`.
2. Add `connection-mark=no-mark` to the FastTrack rule so PCC-marked connections are never FastTracked.
3. Configure the 4-stage PCC mangle pipeline (`both-addresses:2/0` and `2/1`, local WAN accepts, inbound sticky marks, `prerouting` + `output` `mark-routing`).
4. Configure recursive canary host routes (`203.0.113.1` via `10.35.10.1`, `203.0.113.2` via `10.35.20.1`, `scope=10 target-scope=10`) and cross-backed defaults (`distance=1` primary + `distance=2` cross-ISP backup, `check-gateway=ping`, `scope=30 target-scope=11`) in `main`, `to-isp-a`, and `to-isp-b`.

## 4-Point Acceptance Tests
1. `/routing/table/print` shows `fib` on `to-isp-a` and `to-isp-b`.
2. Sending 8 LAN flows from `vrf-lan-sim` (`192.168.35.10-.13` -> `198.51.100.10-.40`, 2 packets each) produces **0% loss**, and both `ISP-A-PCC-HITS` and `ISP-B-PCC-HITS` climb, so both WANs carry traffic, with **0 FastTrack hits** on PCC flows. The exact split varies from run to run because PCC hashes each connection: the Lesson 35 FastTrack demo shows 10 packets on ISP-A and 6 on ISP-B, and the later mangle demo shows 8 on ISP-A and 8 on ISP-B.
3. Enabling `sim-isp-a-outage` on `isp-a` flips `PCC-A-Primary` to `Is` and `PCC-A-Failover-To-B` to `As` (~25s); re-running all 8 flows yields **0% loss** (`ISP-A` = 0, `ISP-B` = 16).
4. Disabling `sim-isp-a-outage` restores `PCC-A-Primary` to `As` (~8s) and automatically restores balanced dual-WAN traffic across both ISPs.
