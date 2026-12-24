# Stage 4 Capstone — Multi-VRF Campus Client Simulator (campus-clients)
# Simulates three physically isolated endpoints on three switchports:
#   ether2 -> vrf-corp  (VLAN 10 Corporate Workstation)
#   ether3 -> vrf-guest (VLAN 20 Guest Laptop)
#   ether4 -> vrf-iot   (VLAN 30 IoT Sensor)

/ip/vrf/add name=vrf-corp  interfaces=ether2 comment="Corporate Workstation VRF"
/ip/vrf/add name=vrf-guest interfaces=ether3 comment="Guest Laptop VRF"
/ip/vrf/add name=vrf-iot   interfaces=ether4 comment="IoT Sensor VRF"

/ip/dhcp-client/add interface=ether2 add-default-route=yes use-peer-dns=no use-peer-ntp=no disabled=no comment="Corp DHCP"
/ip/dhcp-client/add interface=ether3 add-default-route=yes use-peer-dns=no use-peer-ntp=no disabled=no comment="Guest DHCP"
/ip/dhcp-client/add interface=ether4 add-default-route=yes use-peer-dns=no use-peer-ntp=no disabled=no comment="IoT DHCP"
