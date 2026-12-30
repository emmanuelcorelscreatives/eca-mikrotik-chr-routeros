#!/usr/bin/env python3
"""Capture 100% real ground-truth outputs for Lesson 31 (Stage 7 opener):
Routing Table Anatomy: Administrative Distance, Scope & ECMP."""
import sys, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-31/lab")
from lablib31 import boot_all, ssh_run, D, NODES

GT_PATH = f"{D}/ground_truth_outputs.txt"
lines = []
def log(title, node, cmd, out=None):
    if out is None:
        out = ssh_run(node, cmd, timeout=40)
    block = f"=== {title} ===\n[{node}] $ {cmd}\n{out}\n"
    lines.append(block)
    print(f"[GT] {title} ({len(out)} chars)", flush=True)
    return out

boot_all(fresh=True)
for n in NODES:
    ssh_run(n, "/ip/dhcp-client/set [find] add-default-route=no")
time.sleep(2)

# 1. FAILURE FIRST: no route to the remote service
log("01_version", "core-rtr", "/system/resource/print")
log("02_addresses_core", "core-rtr", "/ip/address/print")
log("03_baseline_routes", "core-rtr", "/ip/route/print")
log("04_baseline_routes_detail", "core-rtr", "/ip/route/print detail")
log("05_failure_ping_no_route", "core-rtr", "/ping 198.51.100.10 count=3")
log("06_gw_a_routes", "gw-a", "/ip/route/print")
log("07_gw_b_routes", "gw-b", "/ip/route/print")

# 2. CONNECTED vs STATIC
log("08_add_static_primary", "core-rtr", '/ip/route/add dst-address=198.51.100.0/24 gateway=10.31.12.2 comment="Primary via gw-a"')
log("09_routes_after_static", "core-rtr", "/ip/route/print")
log("10_routes_detail_scope", "core-rtr", "/ip/route/print detail")
log("11_ping_fixed", "core-rtr", "/ping 198.51.100.10 count=3")
log("12_route_check", "core-rtr", "/ip/route/check 198.51.100.10 once")

# 3. ADMINISTRATIVE DISTANCE: floating backup
log("13_add_backup_distance2", "core-rtr", '/ip/route/add dst-address=198.51.100.0/24 gateway=10.31.13.2 distance=2 comment="Backup via gw-b"')
log("14_routes_primary_backup", "core-rtr", "/ip/route/print")
log("15_detail_primary_backup", "core-rtr", "/ip/route/print detail")
log("16_disable_ether2", "core-rtr", "/interface/disable ether2")
time.sleep(2)
log("17_failover_backup_active", "core-rtr", "/ip/route/print")
log("18_failover_detail_inactive_flag", "core-rtr", "/ip/route/print detail")
log("19_ping_during_failover", "core-rtr", "/ping 198.51.100.10 count=3")
log("20_enable_ether2", "core-rtr", "/interface/enable ether2")
time.sleep(4)
log("21_primary_returns", "core-rtr", "/ip/route/print")

# 4. BLACKHOLE
log("22_add_blackhole", "core-rtr", '/ip/route/add dst-address=192.0.2.0/24 blackhole comment="Blackhole TEST-NET-1"')
log("23_blackhole_print", "core-rtr", "/ip/route/print")
log("24_blackhole_detail", "core-rtr", "/ip/route/print detail where dst-address=192.0.2.0/24")
log("25_ping_blackhole", "core-rtr", "/ping 192.0.2.5 count=2")
log("26_routing_route_blackhole_flag", "core-rtr", "/routing/route/print where afi=ip")

# 5. SCOPE & TARGET-SCOPE (recursive next hop)
for gw in ("gw-a", "gw-b"):
    ssh_run(gw, "/interface/bridge/add name=lo-svc")
    ssh_run(gw, "/ip/address/add address=172.16.31.1/32 interface=lo-svc")
    ssh_run(gw, "/ip/address/add address=203.0.113.1/24 interface=lo-svc")
log("27_gw_a_loopbacks", "gw-a", "/ip/address/print")
log("28_add_recursive_route", "core-rtr", '/ip/route/add dst-address=203.0.113.0/24 gateway=172.16.31.1 comment="Recursive via loopback"')
log("29_recursive_inactive_unknown_gw", "core-rtr", "/ip/route/print detail where dst-address=203.0.113.0/24")
log("30_add_loopback_route", "core-rtr", '/ip/route/add dst-address=172.16.31.1/32 gateway=10.31.12.2 comment="Loopback reachable via gw-a"')
log("31_recursive_still_inactive_scope", "core-rtr", '/ip/route/print detail where dst-address~"203.0.113|172.16"')
log("32_ping_recursive_fails", "core-rtr", "/ping 203.0.113.1 count=2")
log("33_raise_target_scope_30", "core-rtr", '/ip/route/set [find comment="Recursive via loopback"] target-scope=30')
log("34_recursive_active", "core-rtr", '/ip/route/print detail where dst-address~"203.0.113|172.16"')
log("35_ping_recursive_ok", "core-rtr", "/ping 203.0.113.1 count=3")
log("36_lower_scope_of_resolver", "core-rtr", '/ip/route/set [find comment="Loopback reachable via gw-a"] scope=10; /ip/route/set [find comment="Recursive via loopback"] target-scope=10')
log("37_resolver_scope10_allows_again", "core-rtr", '/ip/route/print detail where dst-address~"203.0.113|172.16"')
log("38_restore_defaults", "core-rtr", '/ip/route/set [find comment="Loopback reachable via gw-a"] scope=30; /ip/route/set [find comment="Recursive via loopback"] target-scope=30')
log("39_restored", "core-rtr", '/ip/route/print detail where dst-address~"203.0.113|172.16"')

# 6. ECMP
log("40_equal_distance", "core-rtr", '/ip/route/set [find comment="Backup via gw-b"] distance=1')
log("41_ecmp_flags", "core-rtr", "/ip/route/print")
log("42_ecmp_detail", "core-rtr", "/ip/route/print detail")
log("43_ecmp_counters_setup", "core-rtr",
    '/ip/firewall/filter/add chain=output dst-address=198.51.100.10 out-interface=ether2 action=passthrough comment="Count ECMP via gw-a"; '
    '/ip/firewall/filter/add chain=output dst-address=198.51.100.10 out-interface=ether3 action=passthrough comment="Count ECMP via gw-b"')
for i in range(2, 10):
    ssh_run("core-rtr", f'/ip/address/add address=10.31.0.{i}/24 interface=bridge-lan comment="ECMP source {i}"')
log("44_ecmp_sources", "core-rtr", "/ip/address/print where interface=bridge-lan")
outs = []
for i in range(1, 10):
    o = ssh_run("core-rtr", f"/ping 198.51.100.10 count=2 src-address=10.31.0.{i}")
    outs.append(f"src-address=10.31.0.{i}: " + " | ".join(l.strip() for l in o.splitlines() if "sent=" in l or "received" in l))
log("45_ecmp_pings_varied_sources", "core-rtr", "for src 10.31.0.1 .. 10.31.0.9: /ping 198.51.100.10 count=2 src-address=<src>", "\n".join(outs))
log("46_ecmp_split_counters", "core-rtr", "/ip/firewall/filter/print stats")
log("47_final_table", "core-rtr", "/ip/route/print")
log("48_final_routing_route", "core-rtr", "/routing/route/print where afi=ip")

with open(GT_PATH, "w") as f:
    f.write("\n".join(lines))
print(f"DONE: wrote {len(lines)} ground truth sections to {GT_PATH}", flush=True)
