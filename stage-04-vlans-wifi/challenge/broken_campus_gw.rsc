# Stage 4 Capstone Challenge — BROKEN campus-gw Baseline
# Emmanuel Corels Academy (MikroTik CHR & RouterOS 7.25.3)
# Bugs present:
#   1. Zero Layer 3 firewall isolation (Guest & IoT reach Corp and Mgmt freely!)
#   2. CAPsMAN enabled wide-open on all interfaces with no TLS certificates!

/interface/bridge/add name=br-campus vlan-filtering=yes comment="Core Campus Bridge"
/interface/bridge/port/add bridge=br-campus interface=ether2 frame-types=admit-only-vlan-tagged ingress-filtering=yes comment="Trunk to campus-sw"

/interface/bridge/vlan/add bridge=br-campus vlan-ids=10 tagged=br-campus,ether2 comment="VLAN 10 Corporate"
/interface/bridge/vlan/add bridge=br-campus vlan-ids=20 tagged=br-campus,ether2 comment="VLAN 20 Guest"
/interface/bridge/vlan/add bridge=br-campus vlan-ids=30 tagged=br-campus,ether2 comment="VLAN 30 IoT"
/interface/bridge/vlan/add bridge=br-campus vlan-ids=99 tagged=br-campus,ether2 comment="VLAN 99 Management"

/interface/vlan/add name=vlan10-corp  interface=br-campus vlan-id=10
/interface/vlan/add name=vlan20-guest interface=br-campus vlan-id=20
/interface/vlan/add name=vlan30-iot   interface=br-campus vlan-id=30
/interface/vlan/add name=vlan99-mgmt  interface=br-campus vlan-id=99

/ip/address/add address=10.10.10.1/24 interface=vlan10-corp  comment="Corp GW"
/ip/address/add address=10.20.20.1/24 interface=vlan20-guest comment="Guest GW"
/ip/address/add address=10.30.30.1/24 interface=vlan30-iot   comment="IoT GW"
/ip/address/add address=10.99.99.1/24 interface=vlan99-mgmt  comment="Mgmt GW"

/ip/pool/add name=pool-corp  ranges=10.10.10.100-10.10.10.199
/ip/pool/add name=pool-guest ranges=10.20.20.100-10.20.20.199
/ip/pool/add name=pool-iot   ranges=10.30.30.100-10.30.30.199

/ip/dhcp-server/add name=dhcp-corp  interface=vlan10-corp  address-pool=pool-corp  disabled=no
/ip/dhcp-server/add name=dhcp-guest interface=vlan20-guest address-pool=pool-guest disabled=no
/ip/dhcp-server/add name=dhcp-iot   interface=vlan30-iot   address-pool=pool-iot   disabled=no

/ip/dhcp-server/network/add address=10.10.10.0/24 gateway=10.10.10.1 dns-server=10.10.10.1
/ip/dhcp-server/network/add address=10.20.20.0/24 gateway=10.20.20.1 dns-server=10.20.20.1
/ip/dhcp-server/network/add address=10.30.30.0/24 gateway=10.30.30.1 dns-server=10.30.30.1

/ip/firewall/nat/add chain=srcnat out-interface=ether1 action=masquerade comment="Uplink NAT"

# BUG: Naive wide-open CAPsMAN (no interface lock, no TLS certs)
/interface/wifi/capsman/set enabled=yes interfaces=all
