# 2026-12-31 08:50:59 by RouterOS 7.25.3
# system id = 2e+utGNy77K
#
/interface bridge
add name=bridge-oob
/interface ethernet
set [ find default-name=ether3 ] disable-running-check=no name=ether1
set [ find default-name=ether1 ] disable-running-check=no name=ether2
set [ find default-name=ether2 ] disable-running-check=no name=ether3
/ip address
add address=10.33.12.1/30 comment=PE-to-Tenant-A interface=ether2 network=\
    10.33.12.0
add address=10.33.13.1/30 comment=PE-to-Tenant-B interface=ether3 network=\
    10.33.13.0
add address=10.33.250.1/24 comment=OOB-Management interface=bridge-oob \
    network=10.33.250.0
/ip dhcp-client
add default-route-distance=250 interface=ether1 name=client1
/system identity
set name=pe-rtr
/ip vrf
add comment=OOB-Management-VRF interfaces=bridge-oob name=vrf-mgmt
add comment=Tenant-B-VRF interfaces=ether3 name=vrf-beta
add comment=Tenant-A-VRF interfaces=ether2 name=vrf-alpha
/ip route
add comment=Tenant-A-LAN dst-address=192.168.100.0/24 gateway=\
    10.33.12.2@vrf-alpha routing-table=vrf-alpha
add comment=Tenant-B-LAN dst-address=192.168.100.0/24 gateway=\
    10.33.13.2@vrf-beta routing-table=vrf-beta
add comment=Shared-Svc-in-Beta dst-address=10.33.200.0/24 gateway=\
    10.33.13.2@vrf-beta routing-table=vrf-beta
add comment=Leak-Shared-to-Alpha dst-address=10.33.200.0/24 gateway=\
    10.33.13.2@vrf-beta routing-table=vrf-alpha
add comment=Leak-Return-to-Alpha dst-address=10.33.12.0/30 gateway=\
    ether2@vrf-alpha routing-table=vrf-beta
