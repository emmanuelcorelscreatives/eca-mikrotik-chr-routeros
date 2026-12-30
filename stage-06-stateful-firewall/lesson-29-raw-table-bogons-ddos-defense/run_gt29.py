#!/usr/bin/env python3
"""Capture real RouterOS 7.25.3 ground-truth outputs for Lesson 29."""
import os, sys, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-29/lab")
import lablib29 as L

OUT = "/workspace/mikrotik-chr-course/lesson-29/ground_truth_outputs.txt"
logs = []

def step(title, node, cmd, timeout=35):
    print(f"[GT] {title}", flush=True)
    res = L.ssh_run(node, cmd, timeout=timeout)
    logs.append(f"=== {title} [{node}] ===\n$ {cmd}\n{res}\n")
    return res

L.boot_and_configure(fresh=True)
time.sleep(1.5)

# 1. Baseline topology & filter state
step("01_edge_ip_addresses", "edge-fw", "/ip/address/print")
step("02_edge_filter_baseline", "edge-fw", "/ip/firewall/filter/print without-paging")
step("03_edge_raw_empty", "edge-fw", "/ip/firewall/raw/print")
step("04_edge_conntrack_baseline", "edge-fw", "/ip/firewall/connection/print count-only")

# 2. Failure-first: Spoofed bogons + rapid ICMP flood + TCP/HTTP burst hit conntrack & filter
step("05_fail_bogon_ping_10_99", "wan-host", "/ping 203.0.113.2 src-address=10.99.99.10 count=3")
step("06_fail_bogon_ping_192_0_2", "wan-host", "/ping 203.0.113.2 src-address=192.0.2.55 count=3")
step("07_fail_icmp_burst", "wan-host", "/ping 203.0.113.2 src-address=198.51.100.77 interval=20ms count=50")
step("08_fail_tcp_burst", "wan-host", ':for i from=1 to=15 do={ :do { /tool/fetch url="http://203.0.113.2/" src-address=198.51.100.77 keep-result=no duration=1s } on-error={} }')
step("09_fail_conntrack_after_flood", "edge-fw", "/ip/firewall/connection/print count-only")
step("10_fail_conntrack_sample", "edge-fw", "/ip/firewall/connection/print without-paging")
step("11_fail_filter_stats", "edge-fw", "/ip/firewall/filter/print stats without-paging")

# 3. Build BOGONS address list + Raw Prerouting Rules
bogon_cmds = [
    '/ip/firewall/address-list/add list=BOGONS address=0.0.0.0/8 comment="RFC1122-This-Network"',
    '/ip/firewall/address-list/add list=BOGONS address=10.0.0.0/8 comment="RFC1918-Private-A"',
    '/ip/firewall/address-list/add list=BOGONS address=100.64.0.0/10 comment="RFC6598-CGNAT"',
    '/ip/firewall/address-list/add list=BOGONS address=127.0.0.0/8 comment="RFC1122-Loopback"',
    '/ip/firewall/address-list/add list=BOGONS address=169.254.0.0/16 comment="RFC3927-Link-Local"',
    '/ip/firewall/address-list/add list=BOGONS address=172.16.0.0/12 comment="RFC1918-Private-B"',
    '/ip/firewall/address-list/add list=BOGONS address=192.0.2.0/24 comment="RFC5737-TEST-NET-1"',
    '/ip/firewall/address-list/add list=BOGONS address=192.168.0.0/16 comment="RFC1918-Private-C"',
    '/ip/firewall/address-list/add list=BOGONS address=198.18.0.0/15 comment="RFC2544-Benchmark"',
    '/ip/firewall/address-list/add list=BOGONS address=224.0.0.0/4 comment="RFC5771-Multicast"',
    '/ip/firewall/address-list/add list=BOGONS address=240.0.0.0/4 comment="RFC1112-Reserved"',
]
for c in bogon_cmds:
    L.ssh_run("edge-fw", c)
step("12_bogon_list_print", "edge-fw", "/ip/firewall/address-list/print without-paging")

raw_cmds = [
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN src-address-list=DDOS-ATTACKERS action=drop comment="RAW-DROP-DDOS-LIST"',
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN src-address-list=BOGONS action=drop comment="RAW-DROP-WAN-BOGONS"',
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=fin,syn action=drop comment="RAW-DROP-BAD-TCP-SYN-FIN"',
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=syn,rst action=drop comment="RAW-DROP-BAD-TCP-SYN-RST"',
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=!fin,!syn,!rst,!ack action=drop comment="RAW-DROP-TCP-NULL-SCAN"',
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=icmp dst-limit=5,10,src-address/10s action=accept comment="RAW-ALLOW-SAFE-ICMP"',
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=icmp action=drop comment="RAW-DROP-ICMP-FLOOD"',
]
for c in raw_cmds:
    L.ssh_run("edge-fw", c)
time.sleep(1.0)
step("13_raw_rules_print", "edge-fw", "/ip/firewall/raw/print without-paging")

# 4. Demonstrate action=notrack for trusted LAN-to-WAN DNS telemetry
L.ssh_run("edge-fw", '/ip/firewall/raw/add chain=prerouting src-address=10.60.10.10 dst-address=203.0.113.1 protocol=udp dst-port=53 action=notrack comment="RAW-NOTRACK-TRUSTED-DNS-OUT"')
L.ssh_run("edge-fw", '/ip/firewall/raw/add chain=prerouting src-address=203.0.113.1 dst-address=10.60.10.10 protocol=udp src-port=53 action=notrack comment="RAW-NOTRACK-TRUSTED-DNS-IN"')
time.sleep(1.0)
step("14_raw_with_notrack", "edge-fw", "/ip/firewall/raw/print without-paging")

# 5. Kernel SYN cookies + SYN-FLOOD / dst-limit / connection-limit + tarpit in filter
step("15_ip_settings_before", "edge-fw", "/ip/settings/print")
step("16_enable_syncookies", "edge-fw", "/ip/settings/set tcp-syncookies=yes; /ip/settings/print")

# Add SYN-FLOOD jump, connection-limit, and tarpit rules before Public-Web-Service
L.ssh_run("edge-fw", '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp tcp-flags=syn connection-state=new action=jump jump-target=SYN-FLOOD place-before=[find where comment="Public-Web-Service"] comment="Jump-WAN-SYN-To-SYN-FLOOD"')
L.ssh_run("edge-fw", '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=80 connection-limit=8,32 action=add-src-to-address-list address-list=DDOS-ATTACKERS address-list-timeout=10m place-before=[find where comment="Public-Web-Service"] comment="Detect-TCP-Conn-Limit"')
L.ssh_run("edge-fw", '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=80 src-address-list=DDOS-ATTACKERS action=tarpit place-before=[find where comment="Public-Web-Service"] comment="Tarpit-TCP-Abusers"')
L.ssh_run("edge-fw", '/ip/firewall/filter/add chain=SYN-FLOOD protocol=tcp tcp-flags=syn dst-limit=5,10,src-address/10s action=return comment="Allow-Normal-SYN-Rate"')
L.ssh_run("edge-fw", '/ip/firewall/filter/add chain=SYN-FLOOD action=add-src-to-address-list address-list=DDOS-ATTACKERS address-list-timeout=10m comment="Flag-SYN-Flood-Source"')
L.ssh_run("edge-fw", '/ip/firewall/filter/add chain=SYN-FLOOD protocol=tcp action=tarpit comment="Tarpit-SYN-Flood"')
time.sleep(1.0)

step("17_filter_hardened", "edge-fw", "/ip/firewall/filter/print without-paging")

# 6. Live Verification after hardening
L.ssh_run("edge-fw", "/ip/firewall/raw/reset-counters-all")
L.ssh_run("edge-fw", "/ip/firewall/filter/reset-counters-all")
time.sleep(0.5)

step("18_verify_bogon_dropped_10_99", "wan-host", "/ping 203.0.113.2 src-address=10.99.99.10 count=3")
step("19_verify_bogon_dropped_192_0_2", "wan-host", "/ping 203.0.113.2 src-address=192.0.2.55 count=3")
step("20_verify_bogon_dropped_cgnat", "wan-host", "/ping 203.0.113.2 src-address=100.64.5.5 count=3")
step("21_verify_legit_ping_ok", "wan-host", "/ping 203.0.113.2 src-address=203.0.113.1 count=3")
step("22_verify_icmp_flood_clamped", "wan-host", "/ping 203.0.113.2 src-address=198.51.100.77 interval=20ms count=50")
step("23_verify_syn_burst_caught", "wan-host", ':for i from=1 to=18 do={ :do { /tool/fetch url="http://203.0.113.2/" src-address=198.51.100.77 keep-result=no duration=1s } on-error={} }')
step("24_verify_ddos_list", "edge-fw", "/ip/firewall/address-list/print without-paging")
step("25_verify_attacker_blocked_now", "wan-host", "/ping 203.0.113.2 src-address=198.51.100.77 count=3")
step("26_verify_legit_still_works", "wan-host", '/tool/fetch url="http://203.0.113.2/" src-address=203.0.113.1 keep-result=no')
step("27_verify_lan_still_works", "lan-client", "/ping 203.0.113.1 count=3")

# 7. Counters, conntrack & /tool/torch
step("28_raw_stats", "edge-fw", "/ip/firewall/raw/print stats without-paging")
step("29_filter_stats", "edge-fw", "/ip/firewall/filter/print stats without-paging")
step("30_conntrack_after", "edge-fw", "/ip/firewall/connection/print count-only")
step("31_torch_test", "edge-fw", "/tool/torch interface=ether2 ip-protocol=any src-address=0.0.0.0/0 duration=3")
step("32_export_compact", "edge-fw", "/ip/firewall/raw/export; /ip/firewall/filter/export")

with open(OUT, "w") as f:
    f.write("\n".join(logs))
print(f"[GT DONE] wrote {len(logs)} outputs to {OUT}", flush=True)
