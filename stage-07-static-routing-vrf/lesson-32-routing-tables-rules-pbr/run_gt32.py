#!/usr/bin/env python3
"""Run Lesson 32 ground truth commands on live 3-CHR RouterOS 7.25.3 lab."""
import sys, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-32/lab")
from lablib32 import boot_all, ssh_run, D

OUT = f"{D}/ground_truth_outputs.txt"
lines = []

def log(hdr, node, cmd):
    out = ssh_run(node, cmd)
    block = f"\n### [{hdr}] ({node}) $ {cmd}\n{out}\n"
    print(block, flush=True)
    lines.append(block)
    return out

boot_all(fresh=True)

# 0. Baseline verification
log("00_version", "core-rtr", "/system/resource/print")
log("00_addrs", "core-rtr", "/ip/address/print")
log("00_tables_initial", "core-rtr", "/routing/table/print")
log("00_routes_initial", "core-rtr", "/ip/route/print")

# 1. Demo 02: Failure-first — undeclared routing-table & missing fib flag
log("02_fail_undeclared", "core-rtr", '/ip/route/add dst-address=0.0.0.0/0 gateway=10.32.13.2 routing-table=to-isp-b')
log("02_add_nofib", "core-rtr", '/routing/table/add name=to-isp-b')
log("02_tables_nofib", "core-rtr", '/routing/table/print')
log("02_route_nofib", "core-rtr", '/ip/route/add dst-address=0.0.0.0/0 gateway=10.32.13.2 routing-table=to-isp-b comment="Guest-via-ISP-B"')
log("02_routes_nofib", "core-rtr", '/ip/route/print where routing-table=to-isp-b')
log("02_rule_fail_nofib", "core-rtr", '/routing/rule/add src-address=10.32.20.0/24 action=lookup-only-in-table table=to-isp-b comment="Guest-to-ISP-B"')
log("02_enable_fib", "core-rtr", '/routing/table/set [find where name=to-isp-b] fib')
log("02_tables_fib", "core-rtr", '/routing/table/print')

# 2. Demo 03: Custom routing table + /routing/rule source-based PBR verification
log("03_add_rule_guest", "core-rtr", '/routing/rule/add src-address=10.32.20.0/24 action=lookup-only-in-table table=to-isp-b comment="Guest-to-ISP-B"')
log("03_rules_print", "core-rtr", '/routing/rule/print')
ssh_run("gw-a", "/ip/firewall/filter/reset-counters-all")
ssh_run("gw-b", "/ip/firewall/filter/reset-counters-all")
log("03_ping_corp", "core-rtr", '/ping 198.51.100.10 src-address=10.32.10.1 count=4')
log("03_ping_guest", "core-rtr", '/ping 198.51.100.10 src-address=10.32.20.1 count=4')
log("03_gwa_hits", "gw-a", '/ip/firewall/filter/print stats where comment~"WEB"')
log("03_gwb_hits", "gw-b", '/ip/firewall/filter/print stats where comment~"WEB"')

# 3. Demo 04: Rule order trap (internal branch leak) + lookup vs lookup-only-in-table (Pause & Predict)
log("04_branch_broken", "core-rtr", '/ping 10.32.50.10 src-address=10.32.20.1 count=3')
log("04_add_local_main_top", "core-rtr", '/routing/rule/add dst-address=10.32.0.0/16 action=lookup table=main place-before=0 comment="Keep-Internal-in-Main"')
log("04_rules_ordered", "core-rtr", '/routing/rule/print')
log("04_branch_fixed", "core-rtr", '/ping 10.32.50.10 src-address=10.32.20.1 count=3')
# Pause & Predict: disable ether3 (ISP-B down) under lookup-only-in-table vs lookup
log("04_disable_ether3", "core-rtr", '/interface/ethernet/disable ether3')
time.sleep(1.5)
log("04_routes_ispb_down", "core-rtr", '/ip/route/print where routing-table=to-isp-b')
log("04_ping_lookup_only_down", "core-rtr", '/ping 198.51.100.10 src-address=10.32.20.1 count=3')
log("04_switch_to_lookup", "core-rtr", '/routing/rule/set [find where comment="Guest-to-ISP-B"] action=lookup')
log("04_rules_lookup", "core-rtr", '/routing/rule/print')
ssh_run("gw-a", "/ip/firewall/filter/reset-counters-all")
log("04_ping_lookup_fallback", "core-rtr", '/ping 198.51.100.10 src-address=10.32.20.1 count=3')
log("04_gwa_fallback_hits", "gw-a", '/ip/firewall/filter/print stats where comment~"WEB"')
log("04_reenable_ether3", "core-rtr", '/interface/ethernet/enable ether3')
time.sleep(1.5)
ssh_run("gw-b", "/ip/firewall/filter/reset-counters-all")
log("04_ping_ispb_restored", "core-rtr", '/ping 198.51.100.10 src-address=10.32.20.1 count=3')
log("04_gwb_restored_hits", "gw-b", '/ip/firewall/filter/print stats where comment~"WEB"')

# 4. Demo 06: Mangle Policy-Based Routing (L3/L4 mark-connection + mark-routing)
ssh_run("gw-a", "/ip/firewall/filter/reset-counters-all")
ssh_run("gw-b", "/ip/firewall/filter/reset-counters-all")
log("06_ping_app_before", "core-rtr", '/ping 203.0.113.10 src-address=10.32.10.1 count=4')
log("06_gwa_app_before", "gw-a", '/ip/firewall/filter/print stats where comment~"APP"')
log("06_gwb_app_before", "gw-b", '/ip/firewall/filter/print stats where comment~"APP"')
log("06_mangle_out_conn", "core-rtr", '/ip/firewall/mangle/add chain=output dst-address=203.0.113.0/24 connection-mark=no-mark action=mark-connection new-connection-mark=cm-isp-b passthrough=yes comment="Mark-App-Conn-ISP-B"')
log("06_mangle_out_route", "core-rtr", '/ip/firewall/mangle/add chain=output connection-mark=cm-isp-b action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Steer-App-to-ISP-B"')
log("06_mangle_pre_conn", "core-rtr", '/ip/firewall/mangle/add chain=prerouting src-address=10.32.10.0/24 dst-address=203.0.113.0/24 protocol=tcp dst-port=80,443 connection-mark=no-mark action=mark-connection new-connection-mark=cm-isp-b passthrough=yes comment="LAN-Web-Conn-ISP-B"')
log("06_mangle_pre_route", "core-rtr", '/ip/firewall/mangle/add chain=prerouting in-interface=bridge-corp connection-mark=cm-isp-b action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="LAN-Steer-to-ISP-B"')
ssh_run("gw-a", "/ip/firewall/filter/reset-counters-all")
ssh_run("gw-b", "/ip/firewall/filter/reset-counters-all")
log("06_ping_app_after", "core-rtr", '/ping 203.0.113.10 src-address=10.32.10.1 count=4')
log("06_mangle_stats_after", "core-rtr", '/ip/firewall/mangle/print stats')
log("06_gwa_app_after", "gw-a", '/ip/firewall/filter/print stats where comment~"APP"')
log("06_gwb_app_after", "gw-b", '/ip/firewall/filter/print stats where comment~"APP"')

# 5. Demo 07: FastTrack vs Mangle PBR Guard + Full Final Verification
log("07_filter_fasttrack_bad", "core-rtr", '/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection comment="UNSAFE-FastTrack-Breaks-PBR"')
log("07_filter_print_bad", "core-rtr", '/ip/firewall/filter/print')
log("07_filter_fasttrack_fix", "core-rtr", '/ip/firewall/filter/set [find where action=fasttrack-connection] connection-mark=no-mark comment="Safe-FastTrack-Skip-PBR-Marks"')
log("07_filter_accept_est", "core-rtr", '/ip/firewall/filter/add chain=forward connection-state=established,related action=accept comment="Accept-Established-Including-PBR"')
log("07_filter_print_good", "core-rtr", '/ip/firewall/filter/print')
log("07_final_tables", "core-rtr", '/routing/table/print')
log("07_final_rules", "core-rtr", '/routing/rule/print')
log("07_final_routes", "core-rtr", '/ip/route/print')

with open(OUT, "w") as f:
    f.write("".join(lines))
print(f"WROTE {OUT} ({len(lines)} sections)", flush=True)
