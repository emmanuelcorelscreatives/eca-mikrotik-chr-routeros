# Stage 5 Capstone Solution — office-gw (WORKING)
# Full Stage 5 build: arp=reply-only + static ARP + DHCP add-arp=yes + DHCP Relay
# + Split-Horizon DNS + Deterministic Source NAT + Destination NAT + Hairpin NAT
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

# L21: Static ARP for static-IP server on arp=reply-only bridge
/ip/arp/add address=10.50.10.50 mac-address=52:54:00:25:04:02 interface=bridge-lan comment="app-server-static"

# L22: DHCP Server with add-arp=yes + static lease + active DHCP Relay
/ip/pool/add name=pool-office ranges=10.50.10.100-10.50.10.199
/ip/dhcp-server/add name=dhcp-office interface=bridge-lan address-pool=pool-office add-arp=yes disabled=no
/ip/dhcp-server/network/add address=10.50.10.0/24 gateway=10.50.10.1 dns-server=10.50.10.1
/ip/dhcp-server/lease/add address=10.50.10.10 mac-address=52:54:00:25:03:02 server=dhcp-office comment="office-lan-static"
/ip/dhcp-relay/add name=relay-branch interface=bridge-branch dhcp-server=10.50.10.50 local-address=10.50.30.1 disabled=no

# L23: RouterOS DNS Server + Split-Horizon internal override
/ip/dns/set servers=203.0.113.1 allow-remote-requests=yes
/ip/dns/static/add name=portal.ecacorp.lab address=10.50.10.50 comment="split-horizon-internal-portal"
/ip/dns/static/add name=gw.ecacorp.lab address=10.50.10.1 comment="internal-office-gw"

# L24: Deterministic Source NAT + Destination NAT + Hairpin NAT
/ip/firewall/nat/add chain=srcnat out-interface=ether2 action=src-nat to-addresses=203.0.113.2 comment="wan-deterministic-srcnat"
/ip/firewall/nat/add chain=dstnat dst-address=203.0.113.2 protocol=tcp dst-port=8080 action=dst-nat to-addresses=10.50.10.50 to-ports=80 comment="pub-8080-to-app"
/ip/firewall/nat/add chain=srcnat src-address=10.50.10.0/24 dst-address=10.50.10.0/24 out-interface=bridge-lan action=masquerade comment="hairpin-nat-lan"
