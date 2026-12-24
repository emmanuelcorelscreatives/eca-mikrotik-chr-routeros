# Stage 5 Capstone Challenge — office-gw (BROKEN)
# Bugs planted across L21 (ARP), L22 (DHCP), L23 (DNS), and L24 (NAT + Hairpin):
#  1. bridge-lan uses arp=reply-only, but dhcp-office has add-arp=no and app-server has NO static ARP entry!
#  2. dhcp-relay on bridge-branch is disabled!
#  3. /ip/dns has allow-remote-requests=no and NO split-horizon record for portal.ecacorp.lab!
#  4. Source NAT points to wrong interface (ether5), Destination NAT is missing, and Hairpin NAT is missing!
/system/identity/set name=office-gw
/ip/firewall/nat/remove [find]
/ip/firewall/filter/remove [find]
/ip/dhcp-relay/remove [find]
/ip/dhcp-server/lease/remove [find]
/ip/dhcp-server/network/remove [find]
/ip/dhcp-server/remove [find]
/ip/pool/remove [find]
/ip/arp/remove [find where dynamic=no]
/ip/dns/static/remove [find]
/ip/route/remove [find where dynamic=no]
/ip/address/remove [find where dynamic=no]
/interface/bridge/port/remove [find]
/interface/bridge/remove [find]

/interface/bridge/add name=bridge-lan arp=reply-only comment="office-lan-hardened"
/interface/bridge/add name=bridge-branch comment="branch-relay-stub"
/interface/bridge/port/add bridge=bridge-lan interface=ether3
/interface/bridge/port/add bridge=bridge-lan interface=ether4

/ip/address/add address=203.0.113.2/30 interface=ether2 comment="public-wan"
/ip/address/add address=10.50.10.1/24 interface=bridge-lan comment="office-lan-gw"
/ip/address/add address=10.50.30.1/24 interface=bridge-branch comment="branch-stub-gw"
/ip/address/add address=100.64.25.2/30 interface=ether5 comment="cgnat-backup-wan"

/ip/route/add dst-address=198.51.100.0/24 gateway=203.0.113.1 comment="to-public-inet"
/ip/route/add dst-address=198.51.100.81/32 gateway=100.64.25.1 comment="via-cgnat-uplink"

# BROKEN DHCP: add-arp=no breaks arp=reply-only clients!
/ip/pool/add name=pool-office ranges=10.50.10.100-10.50.10.199
/ip/dhcp-server/add name=dhcp-office interface=bridge-lan address-pool=pool-office add-arp=no disabled=no
/ip/dhcp-server/network/add address=10.50.10.0/24 gateway=10.50.10.1 dns-server=10.50.10.1
/ip/dhcp-server/lease/add address=10.50.10.10 mac-address=52:54:00:25:03:02 server=dhcp-office comment="office-lan-static"

# BROKEN DHCP Relay: disabled=yes
/ip/dhcp-relay/add name=relay-branch interface=bridge-branch dhcp-server=10.50.10.50 local-address=10.50.30.1 disabled=yes

# BROKEN DNS: remote requests disabled, no split-horizon static record
/ip/dns/set servers=203.0.113.1 allow-remote-requests=no

# BROKEN NAT: wrong out-interface=ether5, missing dstnat and hairpin
/ip/firewall/nat/add chain=srcnat out-interface=ether5 action=masquerade comment="broken-wrong-wan-nat"
