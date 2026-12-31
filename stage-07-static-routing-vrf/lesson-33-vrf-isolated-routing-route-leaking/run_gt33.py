#!/usr/bin/env python3
"""Run Lesson 33 live ground-truth verification on 3-node CHR 7.25.3 VRF lab."""
import os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from lablib33 import boot_all, reset_pe_to_base, ssh_run

OUT = "/workspace/mikrotik-chr-course/lesson-33/ground_truth_outputs.txt"
REPO_OUT = "/workspace/eca-mikrotik-chr-routeros/stage-07-static-routing-vrf/lesson-33-vrf-isolated-routing-route-leaking/ground_truth_outputs.txt"
RSC_OUT = "/workspace/eca-mikrotik-chr-routeros/stage-07-static-routing-vrf/lesson-33-vrf-isolated-routing-route-leaking/pe_rtr_lesson33.rsc"

lines = []
def log(title, node, cmd, out):
    blk = f"=== {title} [{node}] ===\n$ {cmd}\n{out}\n"
    print(blk, flush=True)
    lines.append(blk)

def run(title, node, cmd):
    out = ssh_run(node, cmd)
    log(title, node, cmd, out)
    return out

if __name__ == "__main__":
    if "--no-boot" not in sys.argv:
        boot_all(fresh=True)
    else:
        reset_pe_to_base()
        time.sleep(1.0)

    # DEMO 1: Failure-first — Overlapping 192.168.100.0/24 collision & zero isolation in main
    run("D1.1 Base interfaces & addresses", "pe-rtr", "/ip/address/print")
    run("D1.2 Cross-tenant leak in main (cust-a pings cust-b transit)", "cust-a", "/ping 10.33.13.2 count=3")
    run("D1.3 Add Tenant A 192.168.100.0/24 in main", "pe-rtr", '/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.12.2 comment="Tenant-A-in-main"')
    run("D1.4 Add Tenant B 192.168.100.0/24 in main (COLLISION!)", "pe-rtr", '/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.13.2 comment="Tenant-B-in-main"')
    run("D1.5 Main table ECMP collision", "pe-rtr", "/ip/route/print where dst-address=192.168.100.0/24")
    run("D1.6 Ping 192.168.100.1 from pe-rtr main", "pe-rtr", "/ping 192.168.100.1 count=4")
    run("D1.7 Check Tenant A hits", "cust-a", "/ip/firewall/filter/print stats where comment=TENANT-A-LAN-HITS")
    run("D1.8 Check Tenant B hits", "cust-b", "/ip/firewall/filter/print stats where comment=TENANT-B-LAN-HITS")

    # DEMO 2: Create VRFs & bind interfaces -> isolated routing tables
    run("D2.1 Remove conflicting main routes", "pe-rtr", "/ip/route/remove [find where static]")
    ssh_run("cust-a", "/ip/firewall/filter/reset-counters [find]")
    ssh_run("cust-b", "/ip/firewall/filter/reset-counters [find]")
    run("D2.2 Create vrf-alpha bound to ether2", "pe-rtr", '/ip/vrf/add name=vrf-alpha interfaces=ether2 comment="Tenant-A-VRF"')
    run("D2.3 Create vrf-beta bound to ether3", "pe-rtr", '/ip/vrf/add name=vrf-beta interfaces=ether3 comment="Tenant-B-VRF"')
    time.sleep(1.5)
    run("D2.4 Inspect /ip/vrf/print", "pe-rtr", "/ip/vrf/print")
    run("D2.5 Auto-created FIB tables in /routing/table/print", "pe-rtr", "/routing/table/print")
    run("D2.6 Connected routes moved into VRFs", "pe-rtr", "/ip/route/print")
    run("D2.7 Add overlapping 192.168.100.0/24 in vrf-alpha", "pe-rtr", '/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.12.2@vrf-alpha routing-table=vrf-alpha comment="Tenant-A-LAN"')
    run("D2.8 Add overlapping 192.168.100.0/24 in vrf-beta", "pe-rtr", '/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.13.2@vrf-beta routing-table=vrf-beta comment="Tenant-B-LAN"')
    run("D2.9 Verify both VRF routes cleanly separated", "pe-rtr", "/ip/route/print where dst-address=192.168.100.0/24")
    run("D2.10 Ping 192.168.100.1 in vrf-alpha", "pe-rtr", "/ping 192.168.100.1 vrf=vrf-alpha count=3")
    run("D2.11 Ping 192.168.100.1 in vrf-beta", "pe-rtr", "/ping 192.168.100.1 vrf=vrf-beta count=3")
    run("D2.12 Verify Tenant A hits (should be 3)", "cust-a", "/ip/firewall/filter/print stats where comment=TENANT-A-LAN-HITS")
    run("D2.13 Verify Tenant B hits (should be 3)", "cust-b", "/ip/firewall/filter/print stats where comment=TENANT-B-LAN-HITS")
    run("D2.14 Prove isolation: cust-a can NO LONGER ping cust-b 10.33.13.2", "cust-a", "/ping 10.33.13.2 count=3")

    # DEMO 3: Controlled Cross-VRF Route Leaking (Pause & Predict one-way vs two-way!)
    ssh_run("cust-b", "/ip/firewall/filter/reset-counters [find]")
    run("D3.1 Add 10.33.200.0/24 inside vrf-beta first", "pe-rtr", '/ip/route/add dst-address=10.33.200.0/24 gateway=10.33.13.2@vrf-beta routing-table=vrf-beta comment="Shared-Svc-in-Beta"')
    run("D3.2 Baseline: cust-a cannot reach 10.33.200.1", "cust-a", "/ping 10.33.200.1 count=3")
    run("D3.3 One-way leak: leak 10.33.200.0/24 into vrf-alpha via @vrf-beta", "pe-rtr", '/ip/route/add dst-address=10.33.200.0/24 gateway=10.33.13.2@vrf-beta routing-table=vrf-alpha comment="Leak-Shared-to-Alpha"')
    run("D3.4 Pause & Predict test: ping from cust-a STILL FAILS (asymmetric!)", "cust-a", "/ping 10.33.200.1 count=3")
    run("D3.5 Check Shared Service hits on cust-b (packets ARRIVED!)", "cust-b", "/ip/firewall/filter/print stats where comment=SHARED-SVC-HITS")
    run("D3.6 Complete symmetric leak: return route 10.33.12.0/30 into vrf-beta via ether2@vrf-alpha", "pe-rtr", '/ip/route/add dst-address=10.33.12.0/30 gateway=ether2@vrf-alpha routing-table=vrf-beta comment="Leak-Return-to-Alpha"')
    run("D3.7 Verify symmetric leaked routes", "pe-rtr", "/ip/route/print where routing-table=vrf-alpha || routing-table=vrf-beta")
    run("D3.8 Test cust-a -> 10.33.200.1 NOW SUCCEEDS!", "cust-a", "/ping 10.33.200.1 count=4")
    run("D3.9 Verify Shared Service hits increased on cust-b", "cust-b", "/ip/firewall/filter/print stats where comment=SHARED-SVC-HITS")
    run("D3.10 Confirm Tenant B transit 10.33.13.2 still isolated from cust-a", "cust-a", "/ping 10.33.13.2 count=2")

    # DEMO 4: Dedicated Management VRF & VRF-Aware Tools/Services
    run("D4.1 Create vrf-mgmt bound to bridge-oob", "pe-rtr", '/ip/vrf/add name=vrf-mgmt interfaces=bridge-oob comment="OOB-Management-VRF"')
    time.sleep(1.5)
    run("D4.2 Inspect all VRFs", "pe-rtr", "/ip/vrf/print")
    run("D4.3 Inspect vrf-mgmt routing table", "pe-rtr", "/ip/route/print where routing-table=vrf-mgmt")
    run("D4.4 Inspect /ip/service/print (VRF column)", "pe-rtr", "/ip/service/print")
    run("D4.5 Traceroute inside vrf-alpha to 192.168.100.1", "pe-rtr", "/tool/traceroute 192.168.100.1 vrf=vrf-alpha count=1 max-hops=3")
    run("D4.6 Traceroute inside vrf-beta to 10.33.200.1", "pe-rtr", "/tool/traceroute 10.33.200.1 vrf=vrf-beta count=1 max-hops=3")
    run("D4.7 Full /ip/vrf/export", "pe-rtr", "/ip/vrf/export")
    run("D4.8 Full /ip/route/export", "pe-rtr", "/ip/route/export")

    txt = "\n".join(lines)
    for p in (OUT, REPO_OUT):
        with open(p, "w") as f:
            f.write(txt)
    rsc = ssh_run("pe-rtr", "/export")
    with open(RSC_OUT, "w") as f:
        f.write(rsc + "\n")
    print(f"WROTE GROUND TRUTH ({len(txt)} chars) + RSC ({len(rsc)} chars)", flush=True)
