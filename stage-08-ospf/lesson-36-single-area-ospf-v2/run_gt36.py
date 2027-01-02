#!/usr/bin/env python3
"""Run-first ground truth for Lesson 36: Single-Area OSPF v2 in RouterOS v7 (instances, areas, templates).

DO NOT RUN while Lesson 35 still uses its lab VMs / recorder (see STATE.md). Boots 3 CHR 7.25.3 VMs.
Usage: python3 run_gt36.py            (fresh boot)
       python3 run_gt36.py --keep     (reuse running VMs)
"""
import re, sys, time
from pathlib import Path
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-36")
import lablib36 as L

D = Path("/workspace/mikrotik-chr-course/lesson-36")
OUT = []

def log(title, body):
    block = f"\n==================== {title} ====================\n{body}\n"
    OUT.append(block)
    print(block, flush=True)
    (D / "ground_truth_outputs.txt").write_text("".join(OUT))

def run(node, cmd, label=None):
    res = L.ssh_run(node, cmd)
    log(label or f"{node}: {cmd}", f"[{node}] {cmd}\n{res}")
    return res

def ospf_setup(node, rid, links):
    for c in [
        f"/routing/ospf/instance/add name=ospf-v2 version=2 router-id={rid}",
        "/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2",
        f"/routing/ospf/interface-template/add area=backbone interfaces={links}",
        "/routing/ospf/interface-template/add area=backbone interfaces=lo,ether4 passive",
    ]:
        run(node, c, f"OSPF SETUP {node}: {c}")

def main():
    L.boot_all(fresh="--keep" not in sys.argv)
    run("r1", "/system/resource/print", "VERSION")
    for n in ("r1", "r2", "r3"):
        run(n, "/ip/address/print", f"BASE ADDRESSES {n}")
        run(n, "/interface/print", f"BASE INTERFACES {n}")
    run("r1", "/ip/route/print", "BEFORE ROUTES r1")
    run("r1", "/ping 192.168.38.1 src-address=192.168.36.1 count=3", "BEFORE PING r1 LAN -> r3 LAN")

    # Failure-first 1: RouterOS v6 network statement
    run("r1", "/routing/ospf/network/add network=10.36.12.0/30 area=backbone", "FAIL-1 v6 NETWORK COMMAND")
    run("r1", "/routing/ospf/network/print", "FAIL-1 v6 NETWORK PRINT")
    # Failure-first 2: template before area exists
    run("r1", "/routing/ospf/interface-template/add area=backbone interfaces=ether2", "FAIL-2 TEMPLATE BEFORE AREA")

    # r1 build, line by line
    run("r1", "/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.36.1", "R1 STEP1 INSTANCE")
    run("r1", "/routing/ospf/instance/print detail", "R1 INSTANCE DETAIL")
    run("r1", "/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2", "R1 STEP2 AREA")
    run("r1", "/routing/ospf/area/print detail", "R1 AREA DETAIL")
    run("r1", "/routing/ospf/interface-template/add area=backbone interfaces=ether2,ether3", "R1 STEP3 TEMPLATE LINKS")
    run("r1", "/routing/ospf/interface-template/add area=backbone interfaces=lo,ether4 passive", "R1 STEP4 TEMPLATE PASSIVE")
    run("r1", "/routing/ospf/interface-template/print detail", "R1 TEMPLATES")
    run("r1", "/routing/ospf/interface/print", "R1 OSPF INTERFACES (ALONE)")
    run("r1", "/routing/ospf/neighbor/print", "R1 NEIGHBORS (ALONE)")

    ospf_setup("r2", "10.255.36.2", "ether2,ether3")
    ospf_setup("r3", "10.255.36.3", "ether2,ether3")
    time.sleep(45)

    for n in ("r1", "r2", "r3"):
        run(n, "/routing/ospf/neighbor/print detail", f"NEIGHBORS {n}")
        run(n, "/routing/ospf/interface/print detail", f"OSPF INTERFACES {n}")
    run("r1", "/routing/ospf/lsa/print", "LSDB r1")
    run("r1", "/routing/ospf/lsa/print detail", "LSDB r1 DETAIL")
    for n in ("r1", "r2", "r3"):
        run(n, "/ip/route/print where ospf", f"OSPF ROUTES {n}")
    run("r1", "/ip/route/print", "ALL ROUTES r1")
    run("r1", "/ping 192.168.38.1 src-address=192.168.36.1 count=3", "AFTER PING r1 LAN -> r3 LAN")
    run("r1", "/ping 192.168.37.1 src-address=192.168.36.1 count=3", "AFTER PING r1 LAN -> r2 LAN")
    run("r1", "/tool/traceroute 10.255.36.3 count=1", "TRACEROUTE r1 -> r3 LOOPBACK (BEFORE CUT)")
    run("r2", "/tool/traceroute 10.255.36.3 count=1", "TRACEROUTE r2 -> r3 (reference)")

    # Pause & predict: cut direct r1-r3 link
    run("r1", "/interface/ethernet/disable ether3", "CUT r1 ether3")
    t0 = time.time()
    converged = None
    for i in range(30):
        time.sleep(3)
        rt = L.ssh_run("r1", "/ip/route/print where ospf and dst-address=192.168.38.0/24")
        if "10.36.12.2" in rt:
            converged = time.time() - t0
            break
    log("CUT CONVERGENCE TIME", f"r1 route to 192.168.38.0/24 via r2 (10.36.12.2) after {converged} s (polled every 3 s)")
    run("r1", "/routing/ospf/neighbor/print", "NEIGHBORS r1 AFTER CUT")
    run("r1", "/ip/route/print where ospf", "OSPF ROUTES r1 AFTER CUT")
    run("r1", "/routing/ospf/lsa/print", "LSDB r1 AFTER CUT")
    run("r1", "/tool/traceroute 10.255.36.3 count=1", "TRACEROUTE r1 -> r3 AFTER CUT")
    run("r1", "/ping 192.168.38.1 src-address=192.168.36.1 count=3", "PING r1 LAN -> r3 LAN AFTER CUT")

    run("r1", "/interface/ethernet/enable ether3", "RESTORE r1 ether3")
    t0 = time.time()
    restored = None
    for i in range(30):
        time.sleep(3)
        rt = L.ssh_run("r1", "/ip/route/print where ospf and dst-address=192.168.38.0/24")
        if "10.36.13.2" in rt:
            restored = time.time() - t0
            break
    log("RESTORE TIME", f"r1 route to 192.168.38.0/24 back via direct link (10.36.13.2) after {restored} s")
    run("r1", "/routing/ospf/neighbor/print", "NEIGHBORS r1 AFTER RESTORE")
    run("r1", "/ip/route/print where ospf", "OSPF ROUTES r1 AFTER RESTORE")
    run("r1", "/tool/traceroute 10.255.36.3 count=1", "TRACEROUTE r1 -> r3 AFTER RESTORE")

    # Template by networks on r3 (toward r2)
    run("r3", "/routing/ospf/interface-template/print detail", "R3 TEMPLATES BEFORE NETWORKS VARIANT")
    run("r3", '/routing/ospf/interface-template/add area=backbone networks=10.36.23.0/30 comment="by-network"', "R3 ADD TEMPLATE BY NETWORK")
    time.sleep(5)
    run("r3", "/routing/ospf/interface/print detail", "R3 OSPF INTERFACES WITH NETWORKS TEMPLATE")
    run("r3", "/routing/ospf/neighbor/print", "R3 NEIGHBORS WITH NETWORKS TEMPLATE")

    for n in ("r1", "r2", "r3"):
        run(n, f"/export file={n}_lesson36", f"EXPORT {n}")
    time.sleep(2)
    for n in ("r1", "r2", "r3"):
        run(n, "/file/print", f"FILES {n}")
        exp = L.ssh_run(n, "/export")
        (D / f"{n}_lesson36.rsc").write_text(exp + "\n")
    print("GROUND TRUTH DONE", flush=True)

def verify_live():
    """Read the current OSPF state without changing routers or saved ground truth."""
    failed = False
    for n in ("r1", "r2", "r3"):
        neighbors = L.ssh_run(n, "/routing/ospf/neighbor/print")
        full = sum("Full" in line for line in neighbors.splitlines())
        peers = []
        lines = neighbors.splitlines()
        for i, line in enumerate(lines):
            if "Full" not in line:
                continue
            found = re.findall(r"10\.255\.36\.[123]", line)
            if not found and i:
                found = re.findall(r"10\.255\.36\.[123]", lines[i - 1])
            peers.extend(x for x in found if x not in peers)
        detail = ", ".join(peers)
        print(f"{n}: {full} OSPF neighbors in Full state" + (f" ({detail})" if detail else ""), flush=True)
        failed |= full < 2
    ping = L.ssh_run("r1", "/ping 192.168.38.1 src-address=192.168.36.1 count=1")
    print("r1 -> 192.168.38.1: " + " | ".join(ping.splitlines()), flush=True)
    return 1 if failed else 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        sys.exit(verify_live())
    main()
