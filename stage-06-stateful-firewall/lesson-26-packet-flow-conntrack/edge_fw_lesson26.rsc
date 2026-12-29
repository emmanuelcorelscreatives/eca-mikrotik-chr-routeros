# Lesson 26: RouterOS v7 Packet Flow & Stateful Connection Tracking
# Emmanuel Corels Academy — MikroTik CHR & RouterOS: From Basics to Advanced Networking
# Topology: lan-client (10.60.10.10/24) <-> edge-fw (LAN 10.60.10.1/24, WAN 203.0.113.2/30) <-> wan-host (203.0.113.1/30, 198.51.100.80/32)

# --- Base Interfaces, Addresses & NAT on edge-fw ---
/interface/list/add name=WAN
/interface/list/add name=LAN
/interface/list/member/add list=WAN interface=ether2
/interface/list/member/add list=LAN interface=ether3
/ip/address/add address=203.0.113.2/30 interface=ether2
/ip/address/add address=10.60.10.1/24 interface=ether3
/ip/route/add dst-address=198.51.100.80/32 gateway=203.0.113.1
/ip/firewall/nat/add chain=srcnat out-interface-list=WAN action=masquerade comment="LAN-to-WAN-NAT"

# --- Production 4-Rule Stateful Forward Policy + FastTrack ---
/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection hw-offload=no comment="0-FastTrack-Established-Related"
/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="1-Accept-Established-Related-Untracked"
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="2-Drop-Invalid"
/ip/firewall/filter/add chain=forward in-interface-list=LAN connection-state=new action=accept comment="3-Allow-LAN-New-Outbound"
/ip/firewall/filter/add chain=forward action=drop comment="4-Default-Drop-All-Other-Forward"

# --- Raw Table Prerouting notrack (Bypasses Conntrack RAM for High-Volume/Monitoring ICMP) ---
/ip/firewall/raw/add chain=prerouting protocol=icmp dst-address=198.51.100.80 action=notrack comment="RAW-NOTRACK-ICMP-MONITOR"
/ip/firewall/raw/add chain=prerouting protocol=icmp src-address=198.51.100.80 action=notrack comment="RAW-NOTRACK-ICMP-REPLY"
