#!/usr/bin/env python3
"""Run-first ground truth for Lesson 39: OSPF Auth, Passive Interfaces, BFD Failover & Fixing Stuck Neighbors.
Boots 3 CHR 7.25.3 VMs in a triangle (r1-r2, r2-r3, r1-r3 direct). Refuses to boot if another lesson's CHR VMs run.
Usage: python3 run_gt39.py          (fresh boot)
       python3 run_gt39.py --keep   (reuse running VMs)
"""
import subprocess, sys, threading, time
from pathlib import Path
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-39")
import lablib39 as L

D = Path("/workspace/mikrotik-chr-course/lesson-39")
OUT = []
NODES = ("r1", "r2", "r3")

def log(title, body):
    block = f"\n==================== {title} ====================\n{body}\n"
    OUT.append(block)
    print(block, flush=True)
    (D / "ground_truth_outputs.txt").write_text("".join(OUT))

def run(node, cmd, label=None, timeout=150):
    res = L.ssh_run(node, cmd, timeout=timeout)
    log(label or f"{node}: {cmd}", f"[{node}] {cmd}\n{res}")
    return res

def guard_other_labs():
    ps = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    busy = [l for l in ps.splitlines() if "lesson-39" not in l and "/lab/chr-" in l and "qemu" in l]
    if busy and "--force" not in sys.argv:
        print("WAITING: other lesson VMs active:\n" + "\n".join(busy)); sys.exit(3)

def neighbors(tag, nodes=NODES):
    for n in nodes:
        run(n, "/routing/ospf/neighbor/print detail", f"{tag} NEIGHBORS {n}")

def routes(tag, nodes=NODES):
    for n in nodes:
        run(n, "/ip/route/print detail where ospf", f"{tag} OSPF ROUTES {n}")

def ifaces(tag, nodes=NODES):
    for n in nodes:
        run(n, "/routing/ospf/interface/print detail", f"{tag} OSPF INTERFACES {n}")

def ospf_log(tag, node, since=None):
    lg = L.ssh_run(node, "/log/print")
    lines = [l for l in lg.splitlines() if ("ospf" in l or "bfd" in l) and (since is None or l.strip()[11:19] >= since)]
    log(f"{tag} LOG {node}", "\n".join(lines))

def export_all(tag):
    for n in NODES:
        (D / "ground_truth" / f"{n}_{tag}.rsc").write_text(L.ssh_run(n, "/export") + "\n")
    log(f"EXPORT {tag}", "saved ground_truth/*_" + tag + ".rsc")

def now(node="r1"):
    return L.ssh_run(node, "/system/clock/print").split("time:")[1].split()[0]

def failover(tag, count):
    res = {}
    def pinger():
        res["ping"] = L.ssh_run("r1", f"/ping 10.255.39.3 count={count} interval=500ms", timeout=200)
    log(f"{tag} BEFORE", L.ssh_run("r1", "/ip/route/print detail where dst-address=10.255.39.3/32") + "\n" + L.ssh_run("r1", "/routing/ospf/neighbor/print") + "\n" + L.ssh_run("r1", "/routing/bfd/session/print detail"))
    th = threading.Thread(target=pinger); th.start()
    time.sleep(4)
    t_break = now()
    tb = time.time()
    log(f"{tag} BREAK at {t_break}", "[r3] /interface/ethernet/disable ether3\n" + L.ssh_run("r3", "/interface/ethernet/disable ether3"))
    changes = []
    while th.is_alive():
        rt = L.ssh_run("r1", "/ip/route/print detail where dst-address=10.255.39.3/32")
        gw = "via-r2(ether2)" if "ether2" in rt else ("direct(ether3)" if "ether3" in rt else "none")
        changes.append((round(time.time() - tb, 1), gw))
        time.sleep(0.4)
    th.join()
    ping = res["ping"]
    lost = [l.split()[0] for l in ping.splitlines() if "timeout" in l]
    summ = [l.strip() for l in ping.splitlines() if "packet-loss" in l]
    log(f"{tag} PING r1 -> 10.255.39.3 (500 ms interval)", ping + f"\nLOST SEQ: {lost}\nSUMMARY: {summ[-1:] }")
    log(f"{tag} POLL r1 route to 10.255.39.3 (seconds after break)", " ".join(f"{a}:{g}" for a, g in changes))
    ospf_log(f"{tag} (break at {t_break})", "r1", since=t_break)
    L.ssh_run("r3", "/interface/ethernet/enable ether3")
    time.sleep(20)
    log(f"{tag} RESTORED", L.ssh_run("r1", "/routing/ospf/neighbor/print") + "\n" + L.ssh_run("r1", "/ip/route/print detail where dst-address=10.255.39.3/32"))

BASE = {
 "r1": [("ether2",), ("ether3",)],
 "r2": [("ether2",), ("ether3",)],
 "r3": [("ether2",), ("ether3",)],
}

def main():
    guard_other_labs()
    L.boot_all(fresh="--keep" not in sys.argv)
    run("r1", "/system/resource/print", "VERSION")
    for n in NODES:
        run(n, "/ip/address/print", f"BASE ADDRESSES {n}")
        run(n, "/interface/ethernet/print", f"BASE ETHERNET {n}")

    # ---------- 1. baseline triangle, r3 LAN deliberately NOT passive ----------
    for n in NODES:
        rid = L.ROUTERS[n][0]
        run(n, f"/routing/ospf/instance/add name=ospf-v2 version=2 router-id={rid}", "S1 " + n)
        run(n, "/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2", "S1 " + n)
        run(n, "/routing/ospf/interface-template/add area=backbone interfaces=ether2 type=ptp", "S1 " + n)
        run(n, "/routing/ospf/interface-template/add area=backbone interfaces=ether3 type=ptp", "S1 " + n)
        if n == "r3":
            run(n, "/routing/ospf/interface-template/add area=backbone interfaces=lo,lan0", "S1 r3 (lan0 NOT passive)")
        else:
            run(n, "/routing/ospf/interface-template/add area=backbone interfaces=lo passive", "S1 " + n)
    time.sleep(45)
    neighbors("S1 BASELINE")
    ifaces("S1 BASELINE")
    routes("S1 BASELINE")
    run("r1", "/ping 10.255.39.3 count=3", "S1 PING r1 -> r3 loopback")
    export_all("s1_baseline")

    # ---------- 2. passive interfaces ----------
    run("r3", "/routing/ospf/interface-template/set [find interfaces=lo,lan0] passive", "S2 PASSIVE r3 lan0+lo")
    time.sleep(3)
    ifaces("S2 AFTER PASSIVE", ("r3",))
    run("r1", "/ip/route/print detail where dst-address=192.168.39.0/24", "S2 r1 route to r3 LAN")
    run("r1", "/ping 192.168.39.1 count=3", "S2 PING r1 -> r3 LAN")
    run("r3", "/routing/ospf/interface-template/print detail", "S2 r3 templates")
    export_all("s2_passive")

    # ---------- 3. authentication ----------
    t = now()
    run("r1", "/routing/ospf/interface-template/set [find interfaces=ether2] auth=sha256 auth-key=Lab39-Key auth-id=1", "S3 AUTH one side only: r1 ether2")
    time.sleep(15)
    neighbors("S3 AUTH MISMATCH +15s", ("r1", "r2"))
    time.sleep(32)
    neighbors("S3 AUTH MISMATCH +47s", ("r1", "r2"))
    routes("S3 AUTH MISMATCH", ("r1",))
    ospf_log("S3 AUTH MISMATCH", "r1", since=t)
    ospf_log("S3 AUTH MISMATCH", "r2", since=t)
    run("r1", "/routing/ospf/interface/print detail where interface=ether2", "S3 r1 ether2 shows auth")
    run("r2", "/routing/ospf/interface-template/set [find interfaces=ether2] auth=sha256 auth-key=Lab39-Key auth-id=1", "S3 AUTH fix: r2 ether2 same auth")
    time.sleep(15)
    neighbors("S3 AUTH FIXED", ("r1", "r2"))
    t = now()
    run("r2", "/routing/ospf/interface-template/set [find interfaces=ether2] auth-key=WrongKey", "S3 AUTH wrong key on r2")
    time.sleep(47)
    neighbors("S3 AUTH WRONG KEY +47s", ("r1", "r2"))
    ospf_log("S3 AUTH WRONG KEY", "r1", since=t)
    run("r2", "/routing/ospf/interface-template/set [find interfaces=ether2] auth-key=Lab39-Key", "S3 AUTH restore key on r2")
    time.sleep(15)
    neighbors("S3 AUTH KEY RESTORED", ("r1", "r2"))
    for n, ifs in (("r1", ["ether3"]), ("r2", ["ether3"]), ("r3", ["ether2", "ether3"])):
        for i in ifs:
            run(n, f"/routing/ospf/interface-template/set [find interfaces={i}] auth=sha256 auth-key=Lab39-Key auth-id=1", f"S3 AUTH all links {n} {i}")
    time.sleep(15)
    neighbors("S3 AUTH ALL LINKS")
    ifaces("S3 AUTH ALL LINKS")
    export_all("s3_auth")

    # ---------- 4. failure first: MTU mismatch on the direct link ----------
    t = now()
    run("r3", "/interface/ethernet/set [find name=ether3] mtu=1400", "S4 MTU r3 ether3 = 1400 (r1 stays 1500)")
    time.sleep(25)
    neighbors("S4 MTU MISMATCH +25s", ("r1", "r3"))
    time.sleep(40)
    neighbors("S4 MTU MISMATCH +65s", ("r1", "r3"))
    routes("S4 MTU MISMATCH", ("r1",))
    ospf_log("S4 MTU MISMATCH", "r3", since=t)
    ospf_log("S4 MTU MISMATCH", "r1", since=t)
    run("r1", "/interface/print", "S4 r1 MTU")
    run("r3", "/interface/print", "S4 r3 MTU")
    run("r1", "/ping 10.255.39.3 count=3", "S4 PING r1 -> r3 loopback (via r2)")
    run("r3", "/interface/ethernet/set [find name=ether3] mtu=1500", "S4 MTU fix r3 ether3 = 1500")
    time.sleep(20)
    neighbors("S4 MTU FIXED", ("r1", "r3"))
    routes("S4 MTU FIXED", ("r1",))

    # ---------- 5. area mismatch on r2-r3 ----------
    t = now()
    run("r2", "/routing/ospf/area/add name=area1 area-id=0.0.0.1 instance=ospf-v2", "S5 AREA add area1 on r2")
    run("r2", "/routing/ospf/interface-template/set [find interfaces=ether3] area=area1", "S5 AREA r2 ether3 -> area1 (r3 stays backbone)")
    time.sleep(10)
    neighbors("S5 AREA MISMATCH +10s", ("r2", "r3"))
    time.sleep(40)
    neighbors("S5 AREA MISMATCH +50s", ("r2", "r3"))
    ospf_log("S5 AREA MISMATCH", "r2", since=t)
    ospf_log("S5 AREA MISMATCH", "r3", since=t)
    run("r2", "/routing/ospf/interface/print detail", "S5 r2 ospf interfaces")
    run("r2", "/routing/ospf/interface-template/set [find interfaces=ether3] area=backbone", "S5 AREA fix r2 ether3 -> backbone")
    time.sleep(20)
    neighbors("S5 AREA FIXED", ("r2", "r3"))
    run("r2", "/routing/ospf/area/remove [find name=area1]", "S5 remove unused area1")
    export_all("s5_after_mismatch_fixes")

    # ---------- 6. failover WITHOUT BFD ----------
    failover("S6 NO-BFD", count=110)

    # ---------- 7. BFD on the direct link, failover WITH BFD ----------
    for n in ("r1", "r3"):
        run(n, "/routing/bfd/configuration/add interfaces=ether3", "S7 BFD config " + n)
        run(n, "/routing/ospf/interface-template/set [find interfaces=ether3 and area=backbone] use-bfd=yes", "S7 BFD use-bfd " + n)
    time.sleep(25)
    for n in ("r1", "r3"):
        run(n, "/routing/bfd/session/print detail", "S7 BFD session " + n)
        run(n, "/routing/bfd/configuration/print detail", "S7 BFD configuration " + n)
    ifaces("S7 BFD", ("r1", "r3"))
    neighbors("S7 BFD", ("r1", "r3"))
    export_all("s7_bfd")
    failover("S7 BFD-ON", count=30)
    failover("S7 BFD-ON repeat", count=30)
    log("DONE", "ground truth complete")

if __name__ == "__main__":
    main()
