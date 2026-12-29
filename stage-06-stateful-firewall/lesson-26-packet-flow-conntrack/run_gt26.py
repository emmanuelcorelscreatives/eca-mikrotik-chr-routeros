#!/usr/bin/env python3
"""Boot Lesson 26 3-node CHR lab and capture all ground-truth CLI outputs."""
import os, sys, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-26/lab")
from lablib26 import boot_all, ssh_cmd, apply_cmds, D

print("=== BOOTING 3-NODE CHR 7.25.3 LAB ===", flush=True)
boot_all(fresh=True)

# Base L3 topology
apply_cmds("wan-host", [
    "/interface/bridge/add name=bridge-ext",
    "/ip/address/add address=203.0.113.1/30 interface=ether2",
    "/ip/address/add address=198.51.100.80/32 interface=bridge-ext",
    "/ip/dns/set allow-remote-requests=yes",
    "/ip/dns/static/add name=app.example.net address=198.51.100.80",
    "/ip/route/add dst-address=10.60.10.0/24 gateway=203.0.113.2",
])

apply_cmds("edge-fw", [
    "/interface/list/add name=WAN",
    "/interface/list/add name=LAN",
    "/interface/list/member/add list=WAN interface=ether2",
    "/interface/list/member/add list=LAN interface=ether3",
    "/ip/address/add address=203.0.113.2/30 interface=ether2",
    "/ip/address/add address=10.60.10.1/24 interface=ether3",
    "/ip/route/add dst-address=198.51.100.80/32 gateway=203.0.113.1",
    "/ip/firewall/nat/add chain=srcnat out-interface-list=WAN action=masquerade comment=\"LAN-to-WAN-NAT\"",
])

apply_cmds("lan-client", [
    "/ip/address/add address=10.60.10.10/24 interface=ether2",
    "/ip/route/add dst-address=198.51.100.80/32 gateway=10.60.10.1",
    "/ip/route/add dst-address=203.0.113.0/30 gateway=10.60.10.1",
])

time.sleep(2.0)

sections = []
def record(title, node, cmd):
    out = ssh_cmd(node, cmd, timeout=25)
    block = f"=== {title} [{node}] ===\nCMD: {cmd}\n{out.strip()}\n"
    sections.append(block)
    print(block, flush=True)
    return out

# 1. Verify baseline connectivity & version
record("01_VERSION", "edge-fw", "/system/resource/print")
record("02_BASE_PING", "lan-client", "/ping 198.51.100.80 count=3")

# 2. Failure-First Demo: Misplaced chain=input drop rule trying to block forwarded traffic
ssh_cmd("edge-fw", '/ip/firewall/filter/add chain=input dst-address=198.51.100.80 action=drop comment="WRONG-CHAIN-DROP"')
ssh_cmd("edge-fw", '/ip/firewall/mangle/add chain=prerouting src-address=10.60.10.10 dst-address=198.51.100.80 action=passthrough comment="TRACE-1-PREROUTING"')
ssh_cmd("edge-fw", '/ip/firewall/mangle/add chain=forward src-address=10.60.10.10 dst-address=198.51.100.80 action=passthrough comment="TRACE-2-FORWARD"')
ssh_cmd("edge-fw", '/ip/firewall/mangle/add chain=postrouting src-address=10.60.10.10 dst-address=198.51.100.80 action=passthrough comment="TRACE-3-POSTROUTING"')
ssh_cmd("edge-fw", '/ip/firewall/filter/reset-counters-all')
ssh_cmd("edge-fw", '/ip/firewall/mangle/reset-counters-all')

record("03_FAILFIRST_PING_THROUGH_INPUT_DROP", "lan-client", "/ping 198.51.100.80 count=4")
record("04_FAILFIRST_FILTER_STATS", "edge-fw", "/ip/firewall/filter/print stats")
record("05_FAILFIRST_MANGLE_TRACE", "edge-fw", "/ip/firewall/mangle/print stats")

# Now prove input DOES catch traffic addressed to the router itself (10.60.10.1)
ssh_cmd("edge-fw", '/ip/firewall/filter/add chain=input src-address=10.60.10.10 protocol=icmp action=passthrough comment="LOCAL-TO-ROUTER-INPUT"')
record("06_LOCAL_PING_TO_ROUTER", "lan-client", "/ping 10.60.10.1 count=3")
record("07_INPUT_COUNTER_HIT", "edge-fw", "/ip/firewall/filter/print stats")

# Clean up failure-first rules
ssh_cmd("edge-fw", '/ip/firewall/filter/remove [find]')
ssh_cmd("edge-fw", '/ip/firewall/mangle/remove [find]')

# 3. Connection Tracking Deep Dive
record("08_CONNTRACK_SETTINGS", "edge-fw", "/ip/firewall/connection/tracking/print")
# Generate live TCP (HTTP fetch), UDP (DNS resolve), and ICMP traffic
record("09_TRAFFIC_HTTP_FETCH", "lan-client", '/tool/fetch url="http://198.51.100.80/" output=none')
record("10_TRAFFIC_DNS_UDP", "lan-client", ':put [:resolve app.example.net server=198.51.100.80]')
record("11_TRAFFIC_ICMP", "lan-client", '/ping 198.51.100.80 count=3')
record("12_CONNTRACK_TABLE_BRIEF", "edge-fw", '/ip/firewall/connection/print where src-address~"10.60.10.10"')
record("13_CONNTRACK_TABLE_DETAIL", "edge-fw", '/ip/firewall/connection/print detail where src-address~"10.60.10.10"')

# 4. Stateful Firewall Rules + Pause & Predict
apply_cmds("edge-fw", [
    '/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="1-Accept-Established-Related-Untracked"',
    '/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="2-Drop-Invalid"',
    '/ip/firewall/filter/add chain=forward in-interface-list=LAN connection-state=new action=accept comment="3-Allow-LAN-New-Outbound"',
    '/ip/firewall/filter/add chain=forward action=drop comment="4-Default-Drop-All-Other-Forward"',
    '/ip/firewall/filter/reset-counters-all',
])
record("14_STATEFUL_RULES_LIST", "edge-fw", '/ip/firewall/filter/print')
record("15_STATEFUL_LAN_HTTP_OK", "lan-client", '/tool/fetch url="http://198.51.100.80/" output=none')
record("16_STATEFUL_WAN_UNSOLICITED_DROP", "wan-host", '/ping 10.60.10.10 count=3')
record("17_STATEFUL_STATS_PROOF", "edge-fw", '/ip/firewall/filter/print stats')

# 5. FastTrack Bypass & Raw Notrack
ssh_cmd("edge-fw", '/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection hw-offload=no place-before=0 comment="0-FastTrack-Established-Related"')
ssh_cmd("edge-fw", '/ip/firewall/filter/reset-counters-all')
record("18_FASTTRACK_HTTP", "lan-client", '/tool/fetch url="http://198.51.100.80/" output=none')
record("19_FASTTRACK_CONN_FLAG", "edge-fw", '/ip/firewall/connection/print where src-address~"10.60.10.10"')
record("20_FASTTRACK_FILTER_STATS", "edge-fw", '/ip/firewall/filter/print stats')

# Raw table notrack for ICMP to 198.51.100.80
ssh_cmd("edge-fw", '/ip/firewall/connection/remove [find where protocol="icmp"]')
ssh_cmd("edge-fw", '/ip/firewall/raw/add chain=prerouting protocol=icmp dst-address=198.51.100.80 action=notrack comment="RAW-NOTRACK-ICMP-MONITOR"')
ssh_cmd("edge-fw", '/ip/firewall/raw/add chain=prerouting protocol=icmp src-address=198.51.100.80 action=notrack comment="RAW-NOTRACK-ICMP-REPLY"')
ssh_cmd("edge-fw", '/ip/firewall/raw/reset-counters-all')
ssh_cmd("edge-fw", '/ip/firewall/filter/reset-counters-all')
record("21_RAW_NOTRACK_PING", "lan-client", '/ping 198.51.100.80 count=4')
record("22_RAW_STATS", "edge-fw", '/ip/firewall/raw/print stats')
record("23_CONNTRACK_NO_ICMP", "edge-fw", '/ip/firewall/connection/print where protocol="icmp"')
record("24_FILTER_UNTRACKED_HIT", "edge-fw", '/ip/firewall/filter/print stats')

gt_path = f"{D}/ground_truth_outputs.txt"
with open(gt_path, "w") as f:
    f.write("\n".join(sections))
print(f"=== WROTE {gt_path} ({len(sections)} sections) ===", flush=True)
