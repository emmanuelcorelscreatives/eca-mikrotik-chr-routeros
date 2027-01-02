#!/usr/bin/env python3
"""Run-first ground truth for Lesson 38: Multi-Area OSPF - ABRs, ASBRs, Stub/NSSA Areas & Summarization.
Boots 3 CHR 7.25.3 VMs (r1 backbone/ASBR -- r2 ABR -- r3 area 1).
refuses to boot if any other lesson's CHR VMs or any screen recorder is active.
Usage: python3 run_gt38.py          (fresh boot)
       python3 run_gt38.py --keep   (reuse running VMs)
"""
import subprocess, sys, time
from pathlib import Path
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-38")
import lablib38 as L

D = Path("/workspace/mikrotik-chr-course/lesson-38")
OUT = []
NODES = ("r1", "r2", "r3")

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
    ps = subprocess.run(["ps", "-eo", "args"], capture_output=True, text=True).stdout
    busy = []
    for l in ps.splitlines():
        if "lesson-38" in l or "run_gt38" in l:
            continue
        if ("/lab/chr-" in l and "qemu" in l) or "record_demos" in l or "ffmpeg" in l and "x11grab" in l:
            busy.append(l)
    if busy and "--force" not in sys.argv:
        print("WAITING: other lesson VMs/recorders active:\n" + "\n".join(busy))
        sys.exit(3)

def routes(tag, nodes=NODES):
    for n in nodes:
        run(n, "/ip/route/print detail where ospf", f"{tag} OSPF ROUTES {n}")

def lsa(tag, node, where=""):
    run(node, f"/routing/ospf/lsa/print {where}".strip(), f"{tag} LSDB {node} {where}".strip())

def neighbors(tag, nodes=NODES):
    for n in nodes:
        run(n, "/routing/ospf/neighbor/print detail", f"{tag} NEIGHBORS {n}")

def areas(tag, nodes=NODES):
    for n in nodes:
        run(n, "/routing/ospf/area/print detail", f"{tag} AREAS {n}")
        run(n, "/routing/ospf/instance/print detail", f"{tag} INSTANCE {n}")

def ping(node, dst, tag, src=None):
    c = f"/ping {dst} count=3" + (f" src-address={src}" if src else "")
    return run(node, c, f"{tag} PING {node} -> {dst}")

def cfg(node, cmds, tag):
    for c in cmds:
        run(node, c, f"{tag} {node}: {c}")

def export_all(tag):
    for n in NODES:
        out = L.ssh_run(n, "/export")
        (D / "ground_truth" / f"{n}_{tag}.rsc").write_text(out + "\n")
    log(f"EXPORT {tag}", "saved ground_truth/*_" + tag + ".rsc")

def main():
    guard_other_labs()
    L.boot_all(fresh="--keep" not in sys.argv)
    run("r1", "/system/resource/print", "VERSION")
    for n in NODES:
        run(n, "/ip/address/print", f"BASE ADDRESSES {n}")
        run(n, "/interface/print", f"BASE INTERFACES {n}")
    run("r1", "/ping 10.38.12.2 count=2", "LINK PING r1 -> r2")
    run("r2", "/ping 10.38.23.2 count=2", "LINK PING r2 -> r3")

    # ---------- 1. multi-area, both non-backbone? area 1 = default type ----------
    cfg("r1", [
        "/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.38.1",
        "/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2",
        "/routing/ospf/interface-template/add area=backbone interfaces=ether2 type=ptp",
        "/routing/ospf/interface-template/add area=backbone interfaces=lo passive",
    ], "S1")
    cfg("r2", [
        "/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.38.2",
        "/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2",
        "/routing/ospf/area/add name=area1 area-id=0.0.0.1 instance=ospf-v2 type=default",
        "/routing/ospf/interface-template/add area=backbone interfaces=ether2 type=ptp",
        "/routing/ospf/interface-template/add area=area1 interfaces=ether3 type=ptp",
        "/routing/ospf/interface-template/add area=backbone interfaces=lo passive",
    ], "S1")
    cfg("r3", [
        "/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.38.3",
        "/routing/ospf/area/add name=area1 area-id=0.0.0.1 instance=ospf-v2 type=default",
        "/routing/ospf/interface-template/add area=area1 interfaces=ether2 type=ptp",
        "/routing/ospf/interface-template/add area=area1 interfaces=lo passive",
        "/routing/ospf/interface-template/add area=area1 interfaces=lan0 passive",
        "/routing/ospf/interface-template/add area=area1 interfaces=lan1 passive",
        "/routing/ospf/interface-template/add area=area1 interfaces=lan2 passive",
        "/routing/ospf/interface-template/add area=area1 interfaces=lan3 passive",
    ], "S1")
    time.sleep(50)
    neighbors("S1 MULTIAREA")
    areas("S1 MULTIAREA")
    for n in NODES:
        run(n, "/routing/ospf/interface/print detail", f"S1 MULTIAREA OSPF INTERFACES {n}")
    lsa("S1 MULTIAREA", "r2")
    lsa("S1 MULTIAREA", "r1")
    lsa("S1 MULTIAREA", "r3")
    routes("S1 MULTIAREA")
    ping("r3", "10.255.38.1", "S1 MULTIAREA", src="10.38.1.1")
    ping("r1", "10.38.3.1", "S1 MULTIAREA")
    export_all("s1_multiarea")

    # ---------- 2. summarization: area range on the ABR ----------
    cfg("r2", ["/routing/ospf/area/range/add area=area1 prefix=10.38.0.0/22 advertise=yes"], "S2 RANGE")
    time.sleep(15)
    run("r2", "/routing/ospf/area/range/print detail", "S2 RANGE r2 ranges")
    routes("S2 RANGE", ("r1", "r2"))
    lsa("S2 RANGE", "r1", "where type=inter-area-prefix")
    run("r2", "/ip/route/print detail where blackhole", "S2 RANGE r2 blackhole routes")
    run("r2", "/routing/route/print detail", "S2 RANGE r2 routing routes (look for discard/blackhole)")
    run("r2", "/ip/route/print detail", "S2 RANGE r2 all ip routes")
    ping("r1", "10.38.2.1", "S2 RANGE")
    ping("r1", "10.38.0.0", "S2 RANGE unused part? network address")
    export_all("s2_range")
    cfg("r2", ["/routing/ospf/area/range/set [find prefix=10.38.0.0/22] advertise=no"], "S2 RANGE advertise=no")
    time.sleep(15)
    routes("S2 RANGE ADVERTISE=NO", ("r1",))
    ping("r1", "10.38.2.1", "S2 RANGE ADVERTISE=NO")
    cfg("r2", ["/routing/ospf/area/range/remove [find]"], "S2 RANGE remove")
    time.sleep(15)
    routes("S2 RANGE REMOVED", ("r1",))

    # ---------- 3. ASBR in the backbone: redistribute static ----------
    cfg("r1", [
        "/ip/route/add dst-address=172.16.38.0/24 blackhole comment=External-Net-A",
        "/ip/route/add dst-address=172.16.39.0/24 blackhole comment=External-Net-B",
        "/routing/ospf/instance/set [find name=ospf-v2] redistribute=static",
    ], "S3 ASBR")
    time.sleep(20)
    areas("S3 ASBR")
    routes("S3 ASBR")
    lsa("S3 ASBR", "r3", "where type=external")
    lsa("S3 ASBR", "r3")
    ping("r3", "172.16.38.1", "S3 ASBR")
    export_all("s3_asbr")

    # ---------- 4. failure-first: area type mismatch (stub on r2 side only) ----------
    cfg("r2", ["/routing/ospf/area/set [find name=area1] type=stub default-cost=10"], "S4 MISMATCH")
    time.sleep(50)
    neighbors("S4 MISMATCH", ("r2", "r3"))
    routes("S4 MISMATCH", ("r3",))
    cfg("r3", ["/routing/ospf/area/set [find name=area1] type=stub"], "S4 FIX stub on r3")
    time.sleep(50)
    neighbors("S4 STUB", ("r2", "r3"))

    # ---------- 5. stub area ----------
    areas("S5 STUB")
    routes("S5 STUB")
    lsa("S5 STUB", "r3")
    ping("r3", "172.16.38.1", "S5 STUB via default?")
    ping("r3", "10.255.38.1", "S5 STUB inter-area")
    export_all("s5_stub")
    # default-cost removed on ABR?
    cfg("r2", ["/routing/ospf/area/set [find name=area1] !default-cost"], "S5 STUB unset default-cost")
    time.sleep(15)
    routes("S5 STUB NO DEFAULT-COST", ("r3",))
    ping("r3", "172.16.38.1", "S5 STUB NO DEFAULT-COST")
    cfg("r2", ["/routing/ospf/area/set [find name=area1] default-cost=10"], "S5 STUB restore default-cost=10")
    time.sleep(15)
    routes("S5 STUB DEFAULT-COST RESTORED", ("r3",))

    # ---------- 6. totally stubby ----------
    cfg("r2", ["/routing/ospf/area/set [find name=area1] no-summaries"], "S6 TOTALLY STUBBY")
    time.sleep(20)
    areas("S6 TOTALLY STUBBY", ("r2", "r3"))
    routes("S6 TOTALLY STUBBY", ("r3", "r2"))
    lsa("S6 TOTALLY STUBBY", "r3")
    ping("r3", "10.255.38.1", "S6 TOTALLY STUBBY")
    ping("r1", "10.38.1.1", "S6 TOTALLY STUBBY reverse")
    export_all("s6_totally_stubby")
    cfg("r2", ["/routing/ospf/area/set [find name=area1] !no-summaries"], "S6 back to stub")
    time.sleep(15)

    # ---------- 7. NSSA with an ASBR inside area 1 ----------
    cfg("r2", ["/routing/ospf/area/set [find name=area1] type=nssa"], "S7 NSSA")
    cfg("r3", ["/routing/ospf/area/set [find name=area1] type=nssa"], "S7 NSSA")
    time.sleep(50)
    neighbors("S7 NSSA", ("r2", "r3"))
    cfg("r3", [
        "/ip/route/add dst-address=192.168.38.0/24 blackhole comment=Branch-External-Net",
        "/routing/ospf/instance/set [find name=ospf-v2] redistribute=static",
    ], "S7 NSSA ASBR r3")
    time.sleep(25)
    areas("S7 NSSA")
    routes("S7 NSSA")
    lsa("S7 NSSA", "r3")
    lsa("S7 NSSA", "r2")
    lsa("S7 NSSA", "r1", "where type=external")
    ping("r1", "192.168.38.1", "S7 NSSA translated external")
    run("r2", "/routing/ospf/area/set [find name=area1] nssa-translator=no", "S7b NSSA translator=no on ABR")
    time.sleep(25)
    lsa("S7b TRANSLATOR=NO", "r1", "where type=external")
    run("r1", "/ip/route/print detail where ospf", "S7b TRANSLATOR=NO OSPF ROUTES r1")
    run("r2", "/routing/ospf/area/set [find name=area1] nssa-translator=yes", "S7c NSSA translator=yes on ABR")
    time.sleep(25)
    lsa("S7c TRANSLATOR=YES", "r1", "where type=external")
    run("r1", "/ip/route/print detail where ospf", "S7c TRANSLATOR=YES OSPF ROUTES r1")
    run("r2", "/routing/ospf/lsa/print detail where type=nssa", "S7c r2 type-7 detail")
    export_all("s7c_nssa_translator")
    ping("r3", "172.16.38.1", "S7 NSSA r3 to backbone external")
    export_all("s7_nssa")

    # ---------- 8. external type/metric via out-filter on r1 ----------
    cfg("r1", [
        '/routing/filter/rule/add chain=ospf-out rule="set ospf-ext-type type2; set ospf-ext-metric 50; accept"',
        "/routing/ospf/instance/set [find name=ospf-v2] out-filter-chain=ospf-out",
    ], "S8 EXT TYPE2")
    time.sleep(20)
    routes("S8 EXT TYPE2", ("r2",))
    lsa("S8 EXT TYPE2", "r2", "where type=external")
    export_all("s8_ext_type2")

    log("GROUND TRUTH DONE", "all stages executed")
    L.kill_vms()
    L.drop_ssh_mux()
    print("VMs OFF", flush=True)

if __name__ == "__main__":
    main()
