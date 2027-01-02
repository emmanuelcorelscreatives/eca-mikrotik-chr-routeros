#!/usr/bin/env python3
"""Run-first ground truth for Lesson 37: OSPF Network Types, DR/BDR Election, Cost Tuning & ECMP.

Runs the Lesson 37 ground-truth checks on the lab VMs
(see STATE.md, WAITING_PIPELINED). Boots 3 CHR 7.25.3 VMs + the l2hub37 broadcast segment.
Usage: python3 run_gt37.py            (fresh boot)
       python3 run_gt37.py --keep     (reuse running VMs)
       python3 run_gt37.py --verify   (read-only state check)
"""
import subprocess, sys, time
from pathlib import Path
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-37")
import lablib37 as L

D = Path("/workspace/mikrotik-chr-course/lesson-37")
OUT = []
NODES = ("r1", "r2", "r3")
RID = {"r1": "10.255.37.1", "r2": "10.255.37.2", "r3": "10.255.37.3"}

def log(title, body):
    block = f"\n==================== {title} ====================\n{body}\n"
    OUT.append(block)
    print(block, flush=True)
    (D / "ground_truth_outputs.txt").write_text("".join(OUT))

def run(node, cmd, label=None):
    res = L.ssh_run(node, cmd)
    log(label or f"{node}: {cmd}", f"[{node}] {cmd}\n{res}")
    return res

def guard_other_labs():
    """Refuse to boot if Lesson 35 or Lesson 36 VMs, or any recorder, are active."""
    ps = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    busy = [l for l in ps.splitlines() if ("lesson-35/lab/chr-" in l or "lesson-36/lab/chr-" in l
            or "record_demos3" in l or "rec_l3" in l) and "run_gt37" not in l]
    if busy and "--force" not in sys.argv:
        print("WAITING_PIPELINED: other lesson VMs/recorders active:\n" + "\n".join(busy))
        sys.exit(3)

def snapshot(tag):
    for n in NODES:
        run(n, "/routing/ospf/neighbor/print detail", f"{tag} NEIGHBORS {n}")
        run(n, "/routing/ospf/interface/print detail", f"{tag} OSPF INTERFACES {n}")
    run("r1", "/routing/ospf/lsa/print", f"{tag} LSDB r1")
    run("r1", "/ip/route/print detail where ospf", f"{tag} OSPF ROUTES r1 DETAIL")

def ospf_setup(node):
    for c in [
        f"/routing/ospf/instance/add name=ospf-v2 version=2 router-id={RID[node]}",
        "/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2",
        "/routing/ospf/interface-template/add area=backbone interfaces=ether2",
        "/routing/ospf/interface-template/add area=backbone interfaces=ether3",
        "/routing/ospf/interface-template/add area=backbone interfaces=ether4",
        "/routing/ospf/interface-template/add area=backbone interfaces=lo passive",
    ]:
        run(node, c, f"OSPF SETUP {node}: {c}")

def main():
    guard_other_labs()
    L.boot_all(fresh="--keep" not in sys.argv)
    run("r1", "/system/resource/print", "VERSION")
    for n in NODES:
        run(n, "/ip/address/print", f"BASE ADDRESSES {n}")
        run(n, "/interface/print", f"BASE INTERFACES {n}")
    # 1 segment L2 check through the hub
    run("r1", "/ping 10.37.123.2 count=2", "SEGMENT PING r1 -> r2")
    run("r1", "/ping 10.37.123.3 count=2", "SEGMENT PING r1 -> r3")
    run("r2", "/ping 10.37.123.3 count=2", "SEGMENT PING r2 -> r3")
    run("r1", "/ping 10.37.12.2 count=2", "PTP PING r1 -> r2")
    run("r1", "/ping 10.37.13.2 count=2", "PTP PING r1 -> r3")

    # 2 build single-area OSPF (Lesson 36 recap)
    for n in NODES:
        ospf_setup(n)
    time.sleep(50)
    snapshot("DEFAULT")
    run("r1", "/routing/ospf/lsa/print where type=network", "NETWORK LSAs (DR originated)")
    run("r1", "/routing/ospf/interface-template/print detail", "TEMPLATES r1 DEFAULT")

    # 6/7 point-to-point network type on the three sides, both ends
    for n, ifs in (("r1", ("ether3", "ether4")), ("r2", ("ether3", "ether4")), ("r3", ("ether3", "ether4"))):
        for i in ifs:
            run(n, f"/routing/ospf/interface-template/set [find interfaces={i}] type=ptp", f"PTP {n} {i}")
    time.sleep(45)
    snapshot("PTP SIDES")

    # 8 failure-first: network-type mismatch on r1 ether4 <-> r3 ether3
    run("r3", "/routing/ospf/interface-template/set [find interfaces=ether3] type=broadcast", "MISMATCH r3 ether3 type=broadcast (r1 ether4 ptp)")
    time.sleep(50)
    run("r1", "/routing/ospf/neighbor/print detail", "MISMATCH NEIGHBORS r1")
    run("r3", "/routing/ospf/neighbor/print detail", "MISMATCH NEIGHBORS r3")
    run("r1", "/routing/ospf/interface/print detail", "MISMATCH INTERFACES r1")
    run("r3", "/routing/ospf/interface/print detail", "MISMATCH INTERFACES r3")
    run("r1", "/ip/route/print where ospf", "MISMATCH ROUTES r1")
    run("r1", "/tool/traceroute 10.255.37.3 count=1", "MISMATCH TRACEROUTE r1 -> r3 LOOPBACK")
    run("r3", "/routing/ospf/interface-template/set [find interfaces=ether3] type=ptp", "FIX r3 ether3 type=ptp")
    time.sleep(50)
    run("r1", "/routing/ospf/neighbor/print detail", "AFTER FIX NEIGHBORS r1")
    run("r3", "/routing/ospf/neighbor/print detail", "AFTER FIX NEIGHBORS r3")

    # 9/10 DR/BDR priority changes
    run("r1", "/routing/ospf/interface-template/set [find interfaces=ether2] priority=200", "PRIORITY r1 ether2 = 200")
    run("r3", "/routing/ospf/interface-template/set [find interfaces=ether2] priority=0", "PRIORITY r3 ether2 = 0")
    time.sleep(15)
    for n in NODES:
        run(n, "/routing/ospf/interface/print detail where interface=ether2", f"PRIORITY CHANGED (no reset) {n}")
        run(n, "/routing/ospf/neighbor/print detail", f"PRIORITY CHANGED (no reset) NEIGHBORS {n}")
    # Force re-election: bounce the segment ports (verify this actually restarts the election)
    for n in NODES:
        L.ssh_run(n, "/interface/ethernet/disable ether2")
    time.sleep(5)
    for n in NODES:
        L.ssh_run(n, "/interface/ethernet/enable ether2")
    log("RE-ELECTION", "ether2 disabled then enabled on r1, r2, r3")
    time.sleep(60)
    for n in NODES:
        run(n, "/routing/ospf/interface/print detail where interface=ether2", f"AFTER RE-ELECTION {n}")
        run(n, "/routing/ospf/neighbor/print detail", f"AFTER RE-ELECTION NEIGHBORS {n}")
    run("r1", "/routing/ospf/lsa/print where type=network", "NETWORK LSAs AFTER RE-ELECTION")

    # 11 default path r1 -> r3 loopback
    run("r1", "/routing/route/print detail where dst-address=10.255.37.3/32", "PATH r1 -> r3 LOOPBACK (DEFAULT COSTS)")
    run("r1", "/tool/traceroute 10.255.37.3 count=1", "TRACEROUTE r1 -> r3 LOOPBACK (DEFAULT COSTS)")

    # 12 cost tuning: raise the cost of the path in use. Which interface is chosen is read from step 11;
    # both candidate outgoing interfaces are raised one at a time and the result recorded.
    run("r1", "/routing/ospf/interface-template/set [find interfaces=ether2] cost=100", "COST r1 ether2 = 100")
    run("r2", "/routing/ospf/interface-template/set [find interfaces=ether2] cost=100", "COST r2 ether2 = 100")
    run("r3", "/routing/ospf/interface-template/set [find interfaces=ether2] cost=100", "COST r3 ether2 = 100")
    time.sleep(20)
    run("r1", "/routing/route/print detail where dst-address=10.255.37.3/32", "PATH r1 -> r3 LOOPBACK (SEGMENT COST 100)")
    run("r1", "/ip/route/print detail where dst-address=10.255.37.3/32", "IP ROUTE r1 -> r3 LOOPBACK (SEGMENT COST 100)")
    run("r1", "/tool/traceroute 10.255.37.3 count=1", "TRACEROUTE (SEGMENT COST 100)")
    run("r1", "/routing/ospf/interface/print detail", "COSTS r1")

    # 13 restore segment cost
    for n in NODES:
        run(n, "/routing/ospf/interface-template/set [find interfaces=ether2] cost=1", f"COST {n} ether2 = 1 (restore)")
    time.sleep(20)
    run("r1", "/routing/route/print detail where dst-address=10.255.37.3/32", "PATH AFTER COST RESTORE")

    # 14 ECMP: make the direct ptp path r1-r3 and the path via r2 equal cost, and keep the segment path
    # from being cheaper. Exact values depend on default costs seen in step 11; candidates recorded here.
    run("r1", "/routing/ospf/interface-template/print detail", "TEMPLATES r1 BEFORE ECMP")
    run("r1", "/routing/ospf/interface-template/set [find interfaces=ether3] cost=1", "ECMP r1 ether3 cost=1")
    run("r2", "/routing/ospf/interface-template/set [find interfaces=ether4] cost=1", "ECMP r2 ether4 cost=1")
    run("r1", "/routing/ospf/interface-template/set [find interfaces=ether4] cost=2", "ECMP r1 ether4 cost=2")
    run("r3", "/routing/ospf/interface-template/set [find interfaces=ether3] cost=2", "ECMP r3 ether3 cost=2")
    for n in NODES:
        run(n, "/routing/ospf/interface-template/set [find interfaces=ether2] cost=5", f"ECMP {n} ether2 cost=5")
    time.sleep(25)
    run("r1", "/ip/route/print detail where dst-address=10.255.37.3/32", "ECMP IP ROUTE r1 -> r3 LOOPBACK")
    run("r1", "/routing/route/print detail where dst-address=10.255.37.3/32", "ECMP ROUTING ROUTE r1 -> r3 LOOPBACK")
    run("r1", "/ip/route/print where ospf", "ECMP ALL OSPF ROUTES r1")
    run("r1", "/tool/traceroute 10.255.37.3 count=1", "ECMP TRACEROUTE r1 -> r3 LOOPBACK")
    run("r3", "/ip/route/print detail where dst-address=10.255.37.1/32", "ECMP REVERSE r3 -> r1 LOOPBACK")

    for n in NODES:
        run(n, f"/export file={n}_lesson37", f"EXPORT {n}")
    time.sleep(2)
    for n in NODES:
        run(n, "/file/print", f"FILES {n}")
        (D / f"{n}_lesson37.rsc").write_text(L.ssh_run(n, "/export") + "\n")
    print("GROUND TRUTH DONE", flush=True)

def verify_live():
    failed = False
    for n in NODES:
        nb = L.ssh_run(n, "/routing/ospf/neighbor/print")
        full = sum("Full" in line for line in nb.splitlines())
        print(f"{n}: {full} neighbors in Full", flush=True)
        failed |= full < 2
    return 1 if failed else 0

if __name__ == "__main__":
    if sys.argv[1:] == ["--verify"]:
        sys.exit(verify_live())
    main()
