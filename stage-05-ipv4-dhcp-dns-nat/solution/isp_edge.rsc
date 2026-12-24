# Stage 5 Capstone Solution — isp-edge (WORKING)
# Public WAN + External DNS + Deterministic RFC 6598 CGNAT port blocks (20000-21999)
/system/identity/set name=isp-edge
/ip/firewall/nat/remove [find]
/ip/firewall/filter/remove [find]
/ip/dns/static/remove [find]
/ip/address/remove [find where dynamic=no]
/interface/bridge/remove [find]

/interface/bridge/add name=bridge-ext comment="external-web-loopback"
/ip/address/add address=203.0.113.1/30 interface=ether2 comment="wan-to-office-gw"
/ip/address/add address=100.64.25.1/30 interface=ether3 comment="cgnat-sub-link"
/ip/address/add address=198.51.100.80/32 interface=bridge-ext comment="external-web-srv"
/ip/address/add address=198.51.100.25/32 interface=bridge-ext comment="cgnat-public-pool"
/ip/address/add address=198.51.100.81/32 interface=bridge-ext comment="cgnat-test-target"

# Upstream external DNS records (public view)
/ip/dns/set allow-remote-requests=yes
/ip/dns/static/add name=portal.ecacorp.lab address=203.0.113.2 comment="public-portal-a"
/ip/dns/static/add name=ext.ecacorp.lab address=198.51.100.80 comment="public-ext-a"

# Deterministic RFC 6598 CGNAT port-block NAT for subscriber 100.64.25.2
/ip/firewall/nat/add chain=srcnat src-address=100.64.25.2 protocol=tcp action=src-nat to-addresses=198.51.100.25 to-ports=20000-21999 comment="cgnat-sub25-tcp"
/ip/firewall/nat/add chain=srcnat src-address=100.64.25.2 protocol=udp action=src-nat to-addresses=198.51.100.25 to-ports=20000-21999 comment="cgnat-sub25-udp"
/ip/firewall/nat/add chain=srcnat src-address=100.64.25.2 action=src-nat to-addresses=198.51.100.25 comment="cgnat-sub25-icmp"
