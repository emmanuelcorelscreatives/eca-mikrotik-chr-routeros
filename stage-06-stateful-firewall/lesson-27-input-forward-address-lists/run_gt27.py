#!/usr/bin/env python3
"""Run live ground-truth commands on the 3-CHR Lesson 27 lab and save to ground_truth_outputs.txt."""
import os, sys, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-27/lab")
from lablib27 import D, boot_and_configure, ssh_run

OUT = f"{D}/ground_truth_outputs.txt"
lines = []

def log(title, host, cmd):
    out = ssh_run(host, cmd, timeout=30)
    block = f"\n=== {title} [{host}] ===\n$ {cmd}\n{out}\n"
    lines.append(block)
    print(f"[GT] {title} ({host}): {len(out)} chars", flush=True)
    return out

boot_and_configure(fresh=True)
time.sleep(2.0)

# 1. Verify RouterOS version & topology
log("01_version", "edge-fw", "/system/resource/print")
log("02_edge_ip", "edge-fw", "/ip/address/print")
log("03_lan_ip", "lan-client", "/ip/address/print")
log("04_wan_ip", "wan-host", "/ip/address/print")

# 2. FAILURE-FIRST: Open router exposure on edge-fw (empty filter table!)
log("05_empty_filter", "edge-fw", "/ip/firewall/filter/print")
log("06_wan_ping_edge", "wan-host", "/ping 203.0.113.2 count=3")
log("07_wan_http_edge_open", "wan-host", '/tool/fetch url="http://203.0.113.2/" mode=http output=none')
log("08_wan_ping_lan_unsolicited", "wan-host", "/ping 10.60.10.10 count=3")
log("09_lan_user_http_edge_open", "lan-client", '/tool/fetch url="http://10.60.10.1/" src-address=10.60.10.50 mode=http output=none')

# 3. Interface Lists & Address Lists on edge-fw
log("10_iflist_create", "edge-fw", "/interface/list/add name=WAN; /interface/list/add name=LAN; /interface/list/add name=MGMT")
log("11_iflist_members", "edge-fw", "/interface/list/member/add list=MGMT interface=ether1; /interface/list/member/add list=WAN interface=ether2; /interface/list/member/add list=LAN interface=ether3")
log("12_iflist_print", "edge-fw", "/interface/list/member/print")

log("13_addrlist_create", "edge-fw",
    '/ip/firewall/address-list/add list=MGMT-ADMINS address=10.60.10.10 comment="Ops Admin Workstation"; '
    '/ip/firewall/address-list/add list=LAN-SUBNETS address=10.60.10.0/24 comment="Trusted Internal LAN"; '
    '/ip/firewall/address-list/add list=BLOCKED-HOSTS address=198.51.100.99 comment="Blocked External Target"')
log("14_addrlist_print", "edge-fw", "/ip/firewall/address-list/print")

# 4. Production INPUT Chain (ordered safely: allow before drop!)
input_rules = [
    '/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="IN-01: Accept established/related/untracked"',
    '/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="IN-02: Drop invalid packets"',
    '/ip/firewall/filter/add chain=input in-interface-list=MGMT action=accept comment="IN-03: Accept out-of-band MGMT port"',
    '/ip/firewall/filter/add chain=input protocol=icmp action=accept comment="IN-04: Accept ICMP diagnostics"',
    '/ip/firewall/filter/add chain=input in-interface-list=LAN src-address-list=MGMT-ADMINS protocol=tcp dst-port=22,80,8291 action=accept comment="IN-05: Accept SSH/WebFig/WinBox from MGMT-ADMINS"',
    '/ip/firewall/filter/add chain=input in-interface-list=LAN protocol=udp dst-port=53 action=accept comment="IN-06: Accept LAN DNS (UDP/53)"',
    '/ip/firewall/filter/add chain=input action=drop log=yes log-prefix="INPUT-DROP: " comment="IN-07: Default-deny all other input"',
]
for idx, r in enumerate(input_rules, 1):
    log(f"15_input_rule_{idx}", "edge-fw", r)
log("16_input_print", "edge-fw", "/ip/firewall/filter/print where chain=input")

# 5. Verify INPUT chain live (admin allowed, regular LAN user blocked, WAN HTTP blocked, WAN ICMP allowed)
log("17_verify_admin_webfig", "lan-client", '/tool/fetch url="http://10.60.10.1/" src-address=10.60.10.10 mode=http output=none')
log("18_verify_reguser_blocked", "lan-client", '/tool/fetch url="http://10.60.10.1/" src-address=10.60.10.50 mode=http output=none duration=3s')
log("19_verify_wan_http_blocked", "wan-host", '/tool/fetch url="http://203.0.113.2/" mode=http output=none duration=3s')
log("20_verify_wan_icmp_allowed", "wan-host", "/ping 203.0.113.2 count=3")
log("21_input_stats", "edge-fw", "/ip/firewall/filter/print stats where chain=input")
log("22_input_logs", "edge-fw", '/log/print where message~"INPUT-DROP"')

# 6. Production FORWARD Chain (FastTrack + stateful + egress address-list + explicit LAN->WAN + dstnat + default-deny)
fwd_rules = [
    '/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection hw-offload=yes comment="FWD-01: FastTrack established/related"',
    '/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="FWD-02: Accept established/related/untracked"',
    '/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="FWD-03: Drop invalid forward packets"',
    '/ip/firewall/filter/add chain=forward in-interface-list=LAN dst-address-list=BLOCKED-HOSTS action=drop log=yes log-prefix="EGRESS-BLOCK: " comment="FWD-04: Block LAN egress to BLOCKED-HOSTS"',
    '/ip/firewall/filter/add chain=forward in-interface-list=LAN out-interface-list=WAN src-address-list=LAN-SUBNETS action=accept comment="FWD-05: Allow trusted LAN-SUBNETS to WAN"',
    '/ip/firewall/filter/add chain=forward in-interface-list=WAN connection-nat-state=dstnat action=accept comment="FWD-06: Allow explicit DST-NAT port forwards"',
    '/ip/firewall/filter/add chain=forward action=drop log=yes log-prefix="FWD-DROP: " comment="FWD-07: Default-deny all other forward traffic"',
]
for idx, r in enumerate(fwd_rules, 1):
    log(f"23_fwd_rule_{idx}", "edge-fw", r)
log("24_fwd_print", "edge-fw", "/ip/firewall/filter/print where chain=forward")

# 7. Verify FORWARD chain live
log("25_verify_lan_to_allowed_ext", "lan-client", "/ping 198.51.100.80 src-address=10.60.10.10 count=3")
log("26_verify_lan_to_blocked_ext", "lan-client", "/ping 198.51.100.99 src-address=10.60.10.10 count=3")
log("27_verify_wan_to_lan_dropped", "wan-host", "/ping 10.60.10.10 count=3")
log("28_fwd_stats", "edge-fw", "/ip/firewall/filter/print stats where chain=forward")
log("29_fwd_logs", "edge-fw", '/log/print where message~"EGRESS-BLOCK|FWD-DROP"')

# 8. Dynamic Address List live update (zero firewall rule edits!)
log("30_addrlist_temp_add", "edge-fw", '/ip/firewall/address-list/add list=MGMT-ADMINS address=10.60.10.50 timeout=5m comment="Temp Maintenance Access"')
log("31_addrlist_print_after", "edge-fw", "/ip/firewall/address-list/print")
log("32_verify_reguser_now_allowed", "lan-client", '/tool/fetch url="http://10.60.10.1/" src-address=10.60.10.50 mode=http output=none')
log("33_all_filter_stats", "edge-fw", "/ip/firewall/filter/print stats")

with open(OUT, "w") as f:
    f.write("".join(lines))
print(f"\n[DONE] Saved ground truth to {OUT} ({len(''.join(lines))} bytes)")
