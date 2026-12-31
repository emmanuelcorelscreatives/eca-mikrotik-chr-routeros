#!/usr/bin/env python3
"""Run-first ground truth for Lesson 35: Stage 7 Finale — PCC Load Balancing & Failover."""
import sys, time
from pathlib import Path
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-35")
import lablib35 as L

D = Path("/workspace/mikrotik-chr-course/lesson-35")
OUT = []

def log(title, body):
    block = f"\n==================== {title} ====================\n{body}\n"
    OUT.append(block)
    print(block, flush=True)

def run(node, cmd, label=None):
    res = L.ssh_run(node, cmd)
    log(label or f"{node}: {cmd}", f"[{node}] {cmd}\n{res}")
    return res

def send_lan_flows(label_prefix):
    """Send 8 distinct LAN->Internet flows from 4 client IPs to 4 servers via vrf-lan-sim."""
    pairs = [
        ("192.168.35.10", "198.51.100.10"),
        ("192.168.35.10", "198.51.100.20"),
        ("192.168.35.11", "198.51.100.10"),
        ("192.168.35.11", "198.51.100.30"),
        ("192.168.35.12", "198.51.100.20"),
        ("192.168.35.12", "198.51.100.40"),
        ("192.168.35.13", "198.51.100.30"),
        ("192.168.35.13", "198.51.100.40"),
    ]
    lines = []
    for src, dst in pairs:
        r = L.ssh_run("isp-b", f"/ping vrf=vrf-lan-sim src-address={src} {dst} count=2 interval=200ms")
        # compact summary
        summ = [ln for ln in r.splitlines() if "sent=" in ln or "timeout" in ln or "host" in ln]
        lines.append(f"{src} -> {dst}: {' | '.join(summ[-2:])}")
    log(f"{label_prefix} LAN FLOWS", "\n".join(lines))

def main():
    L.boot_all(fresh=True)

    run("edge-rtr", "/system/resource/print", "VERSION")
    run("edge-rtr", "/ip/address/print", "BASE ADDRESSES edge-rtr")
    run("isp-b", "/ip/vrf/print", "ISP-B VRF CLIENT SIM")

    # =========================================================================
    # DEMO 1 (Failure-First): FastTrack + PCC Trap (FastTrack bypasses mangle!)
    # =========================================================================
    L.reset_to_base()
    # Set up basic masquerade + two FIB tables + PCC mangle + naive FastTrack WITHOUT connection-mark=no-mark
    setup_pcc = [
        "/routing/table/add name=to-isp-a fib",
        "/routing/table/add name=to-isp-b fib",
        '/ip/firewall/nat/add chain=srcnat out-interface=ether2 action=masquerade comment="NAT-ISP-A"',
        '/ip/firewall/nat/add chain=srcnat out-interface=ether3 action=masquerade comment="NAT-ISP-B"',
        # Recursive canary routes in main
        '/ip/route/add dst-address=203.0.113.1/32 gateway=10.35.10.1 scope=10 target-scope=10 comment="Canary-ISP-A"',
        '/ip/route/add dst-address=203.0.113.2/32 gateway=10.35.20.1 scope=10 target-scope=10 comment="Canary-ISP-B"',
        # Main defaults (ISP-A primary, ISP-B backup)
        '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=1 scope=30 target-scope=11 comment="Main-Primary-ISP-A"',
        '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=2 scope=30 target-scope=11 comment="Main-Backup-ISP-B"',
        # Per-ISP tables WITH automatic cross-ISP failover backup (distance=2)!
        '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=1 scope=30 target-scope=11 routing-table=to-isp-a comment="PCC-A-Primary"',
        '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=2 scope=30 target-scope=11 routing-table=to-isp-a comment="PCC-A-Failover-To-B"',
        '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=1 scope=30 target-scope=11 routing-table=to-isp-b comment="PCC-B-Primary"',
        '/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=2 scope=30 target-scope=11 routing-table=to-isp-b comment="PCC-B-Failover-To-A"',
        # Mangle rules
        '/ip/firewall/mangle/add chain=prerouting dst-address=10.35.10.0/30 in-interface=ether4 action=accept comment="Accept-WAN1-Subnet"',
        '/ip/firewall/mangle/add chain=prerouting dst-address=10.35.20.0/30 in-interface=ether4 action=accept comment="Accept-WAN2-Subnet"',
        '/ip/firewall/mangle/add chain=prerouting in-interface=ether2 connection-mark=no-mark action=mark-connection new-connection-mark=isp-a-conn passthrough=yes comment="In-WAN1-Sticky"',
        '/ip/firewall/mangle/add chain=prerouting in-interface=ether3 connection-mark=no-mark action=mark-connection new-connection-mark=isp-b-conn passthrough=yes comment="In-WAN2-Sticky"',
        '/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=isp-a-conn passthrough=yes comment="PCC-2-0-To-ISP-A"',
        '/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=isp-b-conn passthrough=yes comment="PCC-2-1-To-ISP-B"',
        '/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-a-conn action=mark-routing new-routing-mark=to-isp-a passthrough=no comment="Route-To-ISP-A"',
        '/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-b-conn action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Route-To-ISP-B"',
        '/ip/firewall/mangle/add chain=output connection-mark=isp-a-conn action=mark-routing new-routing-mark=to-isp-a passthrough=no comment="Out-To-ISP-A"',
        '/ip/firewall/mangle/add chain=output connection-mark=isp-b-conn action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Out-To-ISP-B"',
    ]
    for c in setup_pcc:
        L.ssh_run("edge-rtr", c)

    # First test: Add NAIVE FastTrack rule (without connection-mark=no-mark)
    L.ssh_run("edge-rtr", '/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection comment="NAIVE-FASTTRACK-TRAP"')
    L.ssh_run("edge-rtr", '/ip/firewall/filter/add chain=forward connection-state=established,related action=accept comment="Accept-Est-Rel"')
    L.ssh_run("isp-a", "/ip/firewall/filter/reset-counters [find]")
    L.ssh_run("isp-b", "/ip/firewall/filter/reset-counters [find]")
    L.ssh_run("edge-rtr", "/ip/firewall/mangle/reset-counters [find]")
    L.ssh_run("edge-rtr", "/ip/firewall/filter/reset-counters [find]")

    # Send 10-packet ping on a flow that hashes to ISP-B (2/1) to see FastTrack steal packets!
    send_lan_flows("D1-NAIVE-FASTTRACK")
    run("edge-rtr", "/ip/firewall/filter/print stats", "D1 FASTTRACK STATS (NAIVE)")
    run("isp-a", '/ip/firewall/filter/print stats where comment="ISP-A-PCC-HITS"', "D1 ISP-A HITS (NAIVE FASTTRACK)")
    run("isp-b", '/ip/firewall/filter/print stats where comment="ISP-B-PCC-HITS"', "D1 ISP-B HITS (NAIVE FASTTRACK)")

    # Now fix FastTrack: add connection-mark=no-mark so PCC flows NEVER get FastTracked!
    L.ssh_run("edge-rtr", '/ip/firewall/filter/set [find where comment="NAIVE-FASTTRACK-TRAP"] connection-mark=no-mark comment="SAFE-FASTTRACK-UNMARKED-ONLY"')
    L.ssh_run("edge-rtr", "/ip/firewall/connection/remove [find]")
    L.ssh_run("isp-a", "/ip/firewall/filter/reset-counters [find]")
    L.ssh_run("isp-b", "/ip/firewall/filter/reset-counters [find]")
    L.ssh_run("edge-rtr", "/ip/firewall/mangle/reset-counters [find]")
    L.ssh_run("edge-rtr", "/ip/firewall/filter/reset-counters [find]")

    send_lan_flows("D2-PCC-CLEAN")
    run("edge-rtr", "/routing/table/print", "D2 ROUTING TABLES")
    run("edge-rtr", "/ip/firewall/mangle/print stats", "D2 MANGLE STATS (PCC SPLIT)")
    run("isp-a", '/ip/firewall/filter/print stats where comment="ISP-A-PCC-HITS"', "D2 ISP-A HITS (BALANCED)")
    run("isp-b", '/ip/firewall/filter/print stats where comment="ISP-B-PCC-HITS"', "D2 ISP-B HITS (BALANCED)")
    run("edge-rtr", "/ip/route/print where static", "D2 STATIC ROUTES (BOTH UP)")

    # =========================================================================
    # DEMO 3: Live Upstream ISP-A Blackout -> Automatic PCC Failover to ISP-B!
    # =========================================================================
    L.ssh_run("isp-a", "/ip/firewall/filter/reset-counters [find]")
    L.ssh_run("isp-b", "/ip/firewall/filter/reset-counters [find]")
    L.ssh_run("isp-a", '/ip/firewall/filter/enable [find where comment="sim-isp-a-outage"]')
    # Wait for recursive check-gateway=ping to mark 203.0.113.1 unreachable (~25-35s)
    t0 = time.time()
    for _ in range(20):
        rt = L.ssh_run("edge-rtr", '/ip/route/print where comment="PCC-A-Failover-To-B"')
        if "A s" in rt or "As" in rt:
            break
        time.sleep(2.5)
    elapsed = time.time() - t0
    log("D3 FAILOVER CONVERGENCE", f"PCC-A-Failover-To-B became Active in {elapsed:.1f}s")
    run("edge-rtr", "/ip/route/print where static", "D3 ROUTES DURING ISP-A OUTAGE")
    send_lan_flows("D3-DURING-OUTAGE")
    run("isp-a", '/ip/firewall/filter/print stats where comment="ISP-A-PCC-HITS"', "D3 ISP-A HITS (DURING OUTAGE)")
    run("isp-b", '/ip/firewall/filter/print stats where comment="ISP-B-PCC-HITS"', "D3 ISP-B HITS (ALL TRAFFIC ON ISP-B)")

    # Restore ISP-A and verify automatic recovery back to dual-WAN PCC!
    L.ssh_run("isp-a", '/ip/firewall/filter/disable [find where comment="sim-isp-a-outage"]')
    t0 = time.time()
    for _ in range(20):
        rt = L.ssh_run("edge-rtr", '/ip/route/print where comment="PCC-A-Primary"')
        if "A s" in rt or "As" in rt:
            break
        time.sleep(2.5)
    elapsed_rec = time.time() - t0
    log("D3 RECOVERY CONVERGENCE", f"PCC-A-Primary recovered in {elapsed_rec:.1f}s")
    L.ssh_run("isp-a", "/ip/firewall/filter/reset-counters [find]")
    L.ssh_run("isp-b", "/ip/firewall/filter/reset-counters [find]")
    send_lan_flows("D3-AFTER-RECOVERY")
    run("edge-rtr", "/ip/route/print where static", "D3 ROUTES AFTER RECOVERY")
    run("isp-a", '/ip/firewall/filter/print stats where comment="ISP-A-PCC-HITS"', "D3 ISP-A HITS (RECOVERED)")
    run("isp-b", '/ip/firewall/filter/print stats where comment="ISP-B-PCC-HITS"', "D3 ISP-B HITS (RECOVERED)")

    # Export clean RouterOS v7 config
    exp = L.ssh_run("edge-rtr", '/export file=edge_rtr_lesson35; /file/print where name~"edge_rtr_lesson35"')
    log("EXPORT", exp)
    rsc = L.ssh_run("edge-rtr", "/export")
    (D / "edge_rtr_lesson35.rsc").write_text(rsc + "\n")
    (D / "ground_truth_outputs.txt").write_text("".join(OUT))
    print("=== GROUND TRUTH COMPLETE ===", flush=True)

if __name__ == "__main__":
    main()
