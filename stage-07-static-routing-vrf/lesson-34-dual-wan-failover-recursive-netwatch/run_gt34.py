#!/usr/bin/env python3
"""Run-first ground truth verification for Lesson 34 (Dual-WAN Failover with Recursive Routes & Netwatch)."""
import os, sys, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-34")
from lablib34 import D, ssh_run, configure_base_topology, reset_to_base

OUT = []
def log(title, node, cmd, out):
    blk = f"\n=== {title} [{node}] ===\n$ {cmd}\n{out}\n"
    OUT.append(blk)
    print(blk, flush=True)

def run(title, node, cmd):
    out = ssh_run(node, cmd)
    log(title, node, cmd, out)
    return out

configure_base_topology()
reset_to_base()

# Baseline check
run("BASE-01: edge-rtr addresses", "edge-rtr", "/ip/address/print")
run("BASE-02: isp-a addresses", "isp-a", "/ip/address/print")
run("BASE-03: isp-b addresses", "isp-b", "/ip/address/print")

# ==============================================================================
# DEMO 1 (Scene 02): Failure-First — Naive check-gateway=ping During ISP Brownout
# ==============================================================================
run("D1-01: Add naive WAN1 primary", "edge-rtr",
    '/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.10.1 distance=1 check-gateway=ping comment="WAN1-Naive"')
run("D1-02: Add naive WAN2 backup", "edge-rtr",
    '/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.20.1 distance=2 check-gateway=ping comment="WAN2-Naive"')
run("D1-03: Show naive routes", "edge-rtr", "/ip/route/print where dst-address=0.0.0.0/0")
run("D1-04: Baseline ping Internet app", "edge-rtr", "/ping 198.51.100.10 count=3")
run("D1-05: Prove traffic hit ISP-A", "isp-a", '/ip/firewall/filter/print stats where comment="ISP-A-APP-HITS"')

# Trigger upstream ISP-A brownout (10.34.10.1 stays UP & pingable!)
run("D1-06: Enable ISP-A upstream brownout", "isp-a",
    '/ip/firewall/filter/enable [find where comment="sim-isp-a-outage"]')
time.sleep(2.0)
run("D1-07: Local gateway 10.34.10.1 STILL pings!", "edge-rtr", "/ping 10.34.10.1 count=3")
run("D1-08: Naive WAN1 stays Active (As)!", "edge-rtr", "/ip/route/print where dst-address=0.0.0.0/0")
run("D1-09: Internet app 198.51.100.10 is BLACKHOLED!", "edge-rtr", "/ping 198.51.100.10 count=3")

# Restore ISP-A for Demo 2
reset_to_base()

# ==============================================================================
# DEMO 2 (Scene 04): Recursive Routes with scope & target-scope (Pause & Predict)
# ==============================================================================
run("D2-01: Pin Canary A (203.0.113.1/32) via ISP-A", "edge-rtr",
    '/ip/route/add dst-address=203.0.113.1/32 gateway=10.34.10.1 scope=10 target-scope=10 comment="Canary-ISP-A"')
run("D2-02: Pin Canary B (203.0.113.2/32) via ISP-B", "edge-rtr",
    '/ip/route/add dst-address=203.0.113.2/32 gateway=10.34.20.1 scope=10 target-scope=10 comment="Canary-ISP-B"')
run("D2-03: Recursive WAN1 default (distance=1, target-scope=11)", "edge-rtr",
    '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 distance=1 check-gateway=ping target-scope=11 comment="WAN1-Recursive"')
run("D2-04: Recursive WAN2 backup (distance=2, target-scope=11)", "edge-rtr",
    '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 distance=2 check-gateway=ping target-scope=11 comment="WAN2-Recursive"')
time.sleep(2.0)
run("D2-05: Show recursive routes (detail)", "edge-rtr", "/ip/route/print detail where static")
run("D2-06: Baseline ping via ISP-A", "edge-rtr", "/ping 198.51.100.10 count=3")
run("D2-07: Confirm ISP-A hits", "isp-a", '/ip/firewall/filter/print stats where comment="ISP-A-APP-HITS"')

# Trigger upstream ISP-A brownout and measure exact failover time!
t_fail = time.time()
run("D2-08: Trigger ISP-A upstream brownout", "isp-a",
    '/ip/firewall/filter/enable [find where comment="sim-isp-a-outage"]')
failover_sec = None
for i in range(45):
    r_out = ssh_run("edge-rtr", "/ip/route/print where dst-address=0.0.0.0/0")
    lines = r_out.splitlines()
    for idx, line in enumerate(lines):
        if "WAN2-Recursive" in line and idx + 1 < len(lines) and "As" in lines[idx + 1]:
            failover_sec = round(time.time() - t_fail, 1)
            break
    if failover_sec is not None:
        break
    time.sleep(1.0)
log("D2-09: Recursive failover elapsed seconds", "edge-rtr", "# poll", f"failover_sec={failover_sec}")
run("D2-10: Routes AFTER recursive failover", "edge-rtr", "/ip/route/print detail where dst-address=0.0.0.0/0")
run("D2-11: Local gateway 10.34.10.1 STILL responds!", "edge-rtr", "/ping 10.34.10.1 count=2")
run("D2-12: Internet app 198.51.100.10 RECOVERED via ISP-B!", "edge-rtr", "/ping 198.51.100.10 count=3")
run("D2-13: Prove packets hit ISP-B!", "isp-b", '/ip/firewall/filter/print stats where comment="ISP-B-APP-HITS"')

# Restore ISP-A and measure failback
t_rec = time.time()
run("D2-14: Restore ISP-A upstream", "isp-a",
    '/ip/firewall/filter/disable [find where comment="sim-isp-a-outage"]')
failback_sec = None
for i in range(45):
    r_out = ssh_run("edge-rtr", "/ip/route/print where dst-address=0.0.0.0/0")
    lines = r_out.splitlines()
    for idx, line in enumerate(lines):
        if "WAN1-Recursive" in line and idx + 1 < len(lines) and "As" in lines[idx + 1]:
            failback_sec = round(time.time() - t_rec, 1)
            break
    if failback_sec is not None:
        break
    time.sleep(1.0)
log("D2-15: Recursive failback elapsed seconds", "edge-rtr", "# poll", f"failback_sec={failback_sec}")
run("D2-16: Routes AFTER recursive failback", "edge-rtr", "/ip/route/print where dst-address=0.0.0.0/0")
run("D2-17: Ping after failback", "edge-rtr", "/ping 198.51.100.10 count=2")
run("D2-18: Prove ISP-A counter incremented again", "isp-a", '/ip/firewall/filter/print stats where comment="ISP-A-APP-HITS"')

# ==============================================================================
# DEMO 3 (Scene 05): RouterOS v7 Netwatch (type=icmp) + Anti-Flap Blackhole Guard
# ==============================================================================
reset_to_base()
run("D3-01: Add WAN1 default (comment=WAN1-Netwatch, dist=1)", "edge-rtr",
    '/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.10.1 distance=1 comment="WAN1-Netwatch"')
run("D3-02: Add WAN2 default (comment=WAN2-Netwatch, dist=2)", "edge-rtr",
    '/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.20.1 distance=2 comment="WAN2-Netwatch"')
run("D3-03: Pin Netwatch probe 203.0.113.11/32 via ISP-A", "edge-rtr",
    '/ip/route/add dst-address=203.0.113.11/32 gateway=10.34.10.1 distance=1 comment="NW-Probe-ISP-A"')
run("D3-04: Add anti-flap blackhole fallback for 203.0.113.11/32 (dist=254)", "edge-rtr",
    '/ip/route/add dst-address=203.0.113.11/32 blackhole distance=254 comment="NW-Probe-Anti-Leak"')
run("D3-05: Add RouterOS v7 Netwatch type=icmp probe", "edge-rtr",
    '/tool/netwatch/add type=icmp host=203.0.113.11 interval=3s timeout=1s packet-count=3 packet-interval=200ms thr-loss-percent=85% '
    'down-script={/ip/route/set [find where comment="WAN1-Netwatch"] distance=10; :log warning "NETWATCH: ISP-A DOWN -> switched to ISP-B"} '
    'up-script={/ip/route/set [find where comment="WAN1-Netwatch"] distance=1; :log info "NETWATCH: ISP-A UP -> restored primary"} '
    'comment="Monitor-ISP-A"')
time.sleep(5.0)
run("D3-06: Netwatch baseline status (up)", "edge-rtr", "/tool/netwatch/print detail")
run("D3-07: Routes baseline", "edge-rtr", "/ip/route/print where static")

# Trigger ISP-A outage and watch Netwatch react in ~3-6s!
t_nw = time.time()
run("D3-08: Trigger ISP-A upstream brownout", "isp-a",
    '/ip/firewall/filter/enable [find where comment="sim-isp-a-outage"]')
nw_fail_sec = None
for i in range(25):
    nw_out = ssh_run("edge-rtr", "/tool/netwatch/print detail")
    if "status=down" in nw_out:
        nw_fail_sec = round(time.time() - t_nw, 1)
        break
    time.sleep(0.5)
log("D3-09: Netwatch failover elapsed seconds", "edge-rtr", "# poll", f"nw_fail_sec={nw_fail_sec}")
run("D3-10: Netwatch status AFTER outage", "edge-rtr", "/tool/netwatch/print detail")
run("D3-11: Routes AFTER Netwatch failover (WAN1 dist=10, WAN2 As)", "edge-rtr", "/ip/route/print where dst-address=0.0.0.0/0")
run("D3-12: RouterOS log showing Netwatch warning", "edge-rtr", '/log/print where message~"NETWATCH"')
run("D3-13: Internet app 198.51.100.10 ping via ISP-B", "edge-rtr", "/ping 198.51.100.10 count=3")
run("D3-14: Prove ISP-B served the traffic!", "isp-b", '/ip/firewall/filter/print stats where comment="ISP-B-APP-HITS"')

# Restore ISP-A and watch Netwatch failback!
t_nw_up = time.time()
run("D3-15: Restore ISP-A upstream", "isp-a",
    '/ip/firewall/filter/disable [find where comment="sim-isp-a-outage"]')
nw_rec_sec = None
for i in range(25):
    nw_out = ssh_run("edge-rtr", "/tool/netwatch/print detail")
    if "status=up" in nw_out:
        nw_rec_sec = round(time.time() - t_nw_up, 1)
        break
    time.sleep(0.5)
log("D3-16: Netwatch failback elapsed seconds", "edge-rtr", "# poll", f"nw_rec_sec={nw_rec_sec}")
run("D3-17: Netwatch status AFTER recovery", "edge-rtr", "/tool/netwatch/print detail")
run("D3-18: Routes AFTER Netwatch failback (WAN1 dist=1 As)", "edge-rtr", "/ip/route/print where dst-address=0.0.0.0/0")
run("D3-19: RouterOS log showing Netwatch recovery", "edge-rtr", '/log/print where message~"NETWATCH"')

with open(f"{D}/ground_truth_outputs.txt", "w") as f:
    f.write("".join(OUT))

rsc = ssh_run("edge-rtr", "/export")
with open(f"{D}/edge_rtr_lesson34.rsc", "w") as f:
    f.write(rsc + "\n")

print(f"\n[GROUND TRUTH COMPLETE] Recursive failover={failover_sec}s failback={failback_sec}s | Netwatch failover={nw_fail_sec}s failback={nw_rec_sec}s", flush=True)
