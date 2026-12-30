#!/usr/bin/env python3
"""Run all Lesson 28 commands on the live 3-CHR lab and capture ground_truth_outputs.txt."""
import os, sys, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-28/lab")
from lablib28 import ssh_run

D = "/workspace/mikrotik-chr-course/lesson-28"
OUT = f"{D}/ground_truth_outputs.txt"
lines = []

def rec(title, node, cmd):
    out = ssh_run(node, cmd, timeout=25)
    block = f"=== {title} [{node}] ===\n$ {cmd}\n{out}\n"
    lines.append(block)
    print(f"[GT] {title} [{node}] -> {len(out)} chars", flush=True)
    return out

# 0. Verify base topology
rec("01_edge_ip", "edge-fw", "/ip/address/print")
rec("02_wan_ip", "wan-host", "/ip/address/print")
rec("03_lan_ip", "lan-client", "/ip/address/print")
rec("04_ping_wan_to_edge", "wan-host", "/ping 203.0.113.2 count=2")
rec("05_ping_attacker_to_edge", "wan-host", "/ping 203.0.113.2 src-address=198.51.100.10 count=2")

# 1. Baseline safe firewall + Failure-First (wide-open WAN SSH)
for c in [
    "/ip/firewall/filter/remove [find]",
    "/ip/firewall/address-list/remove [find]",
    '/ip/firewall/address-list/add list=MGMT-LAN address=10.60.10.10 comment="Admin-Workstation"',
    '/ip/firewall/filter/add chain=input in-interface=ether1 action=accept comment="Lab-Mgmt-Safe"',
    '/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="Allow-Established-Related"',
    '/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="Drop-Invalid"',
    '/ip/firewall/filter/add chain=input in-interface=ether3 src-address-list=MGMT-LAN action=accept comment="Allow-LAN-Admin"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 action=accept comment="NAIVE-OPEN-WAN-SSH"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 action=drop log=yes log-prefix="WAN-INPUT-DROP: " comment="Drop-All-Other-WAN"',
]:
    ssh_run("edge-fw", c)
time.sleep(1.0)
rec("06_naive_filter_rules", "edge-fw", "/ip/firewall/filter/print")

# Failure-first: attacker IP (198.51.100.10) probes wide-open WAN SSH port 22
rec("07_naive_ssh_probe_1", "wan-host", '/tool/fetch url="http://203.0.113.2:22" src-address=198.51.100.10 duration=1s')
rec("08_naive_ssh_probe_2", "wan-host", '/tool/fetch url="http://203.0.113.2:22" src-address=198.51.100.10 duration=1s')
rec("09_naive_stats", "edge-fw", "/ip/firewall/filter/print stats")

# 2. Dynamic Address Lists: Multi-Stage SSH Brute-Force Trap
# Note: in /ip/firewall/filter, add-src-to-address-list always continues to the next rule (no passthrough param needed).
# Order MUST be highest stage to lowest stage so one packet does not cascade through all stages!
ssh_run("edge-fw", '/ip/firewall/filter/remove [find where comment~"NAIVE|Drop-All-Other-WAN"]')
for c in [
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 src-address-list=SSH-BLACKLIST action=drop log=yes log-prefix="SSH-BRUTE-DROP: " comment="Drop-SSH-Blacklist"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-3 action=add-src-to-address-list address-list=SSH-BLACKLIST address-list-timeout=1d comment="SSH-Stage3-to-Blacklist"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-2 action=add-src-to-address-list address-list=SSH-STAGE-3 address-list-timeout=1m comment="SSH-Stage2-to-Stage3"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-1 action=add-src-to-address-list address-list=SSH-STAGE-2 address-list-timeout=1m comment="SSH-Stage1-to-Stage2"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new action=add-src-to-address-list address-list=SSH-STAGE-1 address-list-timeout=1m comment="SSH-First-Attempt-Stage1"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 action=accept comment="Accept-NonBlacklisted-SSH"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 action=drop log=yes log-prefix="WAN-INPUT-DROP: " comment="Drop-All-Other-WAN"',
]:
    ssh_run("edge-fw", c)
time.sleep(1.0)
rec("10_bruteforce_rules", "edge-fw", "/ip/firewall/filter/print")

# Trigger 5 attempts from attacker IP 198.51.100.10
for i in range(1, 6):
    out = ssh_run("wan-host", '/tool/fetch url="http://203.0.113.2:22" src-address=198.51.100.10 duration=1s')
    time.sleep(0.4)
    if i in (1, 3, 4, 5):
        rec(f"11_bruteforce_after_attempt_{i}", "edge-fw", "/ip/firewall/address-list/print")
    if i == 5:
        lines.append(f"=== 11b_attempt_5_client_output [wan-host] ===\n{out}\n")

rec("12_bruteforce_fw_log", "edge-fw", '/log/print where topics~"firewall" and message~"SSH-BRUTE-DROP"')
rec("13_bruteforce_stats", "edge-fw", "/ip/firewall/filter/print stats")

# 3. Sequential 3-Port Knocking (Stealth SSH behind 4101 -> 7202 -> 9303)
ssh_run("edge-fw", '/ip/firewall/filter/remove [find where comment~"Drop-SSH-Blacklist|SSH-Stage|SSH-First|Accept-NonBlacklisted|Drop-All-Other-WAN"]')
for c in [
    '/ip/firewall/filter/add chain=input in-interface=ether2 src-address-list=SSH-BLACKLIST action=drop log=yes log-prefix="SSH-BRUTE-DROP: " comment="Drop-SSH-Blacklist"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=4101 action=add-src-to-address-list address-list=KNOCK-STAGE-1 address-list-timeout=15s comment="Port-Knock-Stage-1"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=7202 src-address-list=KNOCK-STAGE-1 action=add-src-to-address-list address-list=KNOCK-STAGE-2 address-list-timeout=15s comment="Port-Knock-Stage-2"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=9303 src-address-list=KNOCK-STAGE-2 action=add-src-to-address-list address-list=KNOCK-UNLOCKED address-list-timeout=15m log=yes log-prefix="KNOCK-UNLOCK: " comment="Port-Knock-Unlock-SSH"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 src-address-list=KNOCK-UNLOCKED action=accept comment="Allow-Knocked-SSH"',
    '/ip/firewall/filter/add chain=input in-interface=ether2 action=drop log=yes log-prefix="WAN-INPUT-DROP: " comment="Drop-All-Other-WAN"',
]:
    ssh_run("edge-fw", c)
time.sleep(1.0)
rec("14_portknock_rules", "edge-fw", "/ip/firewall/filter/print")

# Test A: Remote admin (203.0.113.1) tries SSH BEFORE knocking -> dropped!
rec("15_ssh_before_knock", "wan-host", '/tool/fetch url="http://203.0.113.2:22" src-address=203.0.113.1 duration=2s')
rec("16_log_before_knock", "edge-fw", '/log/print where topics~"firewall" and message~"WAN-INPUT-DROP"')

# Test B: Wrong knock order (7202 then 9303 without 4101) -> KNOCK-UNLOCKED stays empty!
ssh_run("wan-host", '/tool/fetch url="http://203.0.113.2:7202" src-address=203.0.113.1 duration=1s')
ssh_run("wan-host", '/tool/fetch url="http://203.0.113.2:9303" src-address=203.0.113.1 duration=1s')
time.sleep(0.5)
rec("17_addrlist_after_wrong_knock", "edge-fw", '/ip/firewall/address-list/print where list~"KNOCK"')

# Test C: Correct knock sequence (4101 -> 7202 -> 9303) from 203.0.113.1!
ssh_run("wan-host", '/tool/fetch url="http://203.0.113.2:4101" src-address=203.0.113.1 duration=1s')
time.sleep(0.5)
rec("18_after_knock_1", "edge-fw", '/ip/firewall/address-list/print where list~"KNOCK"')
ssh_run("wan-host", '/tool/fetch url="http://203.0.113.2:7202" src-address=203.0.113.1 duration=1s')
time.sleep(0.5)
rec("19_after_knock_2", "edge-fw", '/ip/firewall/address-list/print where list~"KNOCK"')
ssh_run("wan-host", '/tool/fetch url="http://203.0.113.2:9303" src-address=203.0.113.1 duration=1s')
time.sleep(0.5)
rec("20_after_knock_3", "edge-fw", "/ip/firewall/address-list/print")
rec("21_log_knock_unlock", "edge-fw", '/log/print where topics~"firewall" and message~"KNOCK-UNLOCK"')

# Verify SSH port 22 from 203.0.113.1 now gets accepted
rec("22_ssh_after_knock", "wan-host", '/tool/fetch url="http://203.0.113.2:22" src-address=203.0.113.1 duration=2s')
rec("23_final_filter_stats", "edge-fw", "/ip/firewall/filter/print stats")

# Test D: Blacklisted attacker (198.51.100.10) tries to knock 4101 -> still blocked by Drop-SSH-Blacklist!
ssh_run("wan-host", '/tool/fetch url="http://203.0.113.2:4101" src-address=198.51.100.10 duration=1s')
time.sleep(0.4)
rec("24_attacker_knock_blocked", "edge-fw", '/ip/firewall/address-list/print where address=198.51.100.10')

# Test E: LAN Admin (10.60.10.10) still reaches edge-fw without knocking
rec("25_lan_admin_ping", "lan-client", "/ping 10.60.10.1 src-address=10.60.10.10 count=2")
rec("26_export_firewall", "edge-fw", "/ip/firewall/export")

with open(OUT, "w") as f:
    f.write("\n".join(lines))
print(f"[GT28 CLEAN COMPLETE] Wrote {len(lines)} sections to {OUT}")
