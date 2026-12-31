# Stage 7 Finale Challenge — Verified Solution

Apply `solution_edge_rtr_pcc_failover.rsc` on `edge-rtr` (after `lablib35.py` baseline) to resolve all four Stage 7 bugs:
1. Custom tables `to-isp-a` and `to-isp-b` declared with `fib`.
2. FastTrack restricted to `connection-mark=no-mark`.
3. Complete 4-stage PCC mangle pipeline (local WAN accepts, inbound sticky marks, `both-addresses:2/0` & `2/1`, `prerouting` & `output` `mark-routing`).
4. Recursive canaries (`203.0.113.1`, `203.0.113.2`, `scope=10 target-scope=10`) and cross-backed `distance=1` / `distance=2` failover defaults in `main`, `to-isp-a`, and `to-isp-b`.
