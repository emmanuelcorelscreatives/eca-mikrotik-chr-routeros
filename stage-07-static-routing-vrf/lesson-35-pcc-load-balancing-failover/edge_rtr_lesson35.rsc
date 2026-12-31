# 2026-12-31 17:12:14 by RouterOS 7.25.3
# system id = deHQfb7pRsC
#
/interface ethernet
set [ find default-name=ether4 ] comment=Office-LAN disable-running-check=no \
    name=ether1
set [ find default-name=ether1 ] disable-running-check=no name=ether2
set [ find default-name=ether2 ] comment=WAN1-ISP-A disable-running-check=no \
    name=ether3
set [ find default-name=ether3 ] comment=WAN2-ISP-B disable-running-check=no \
    name=ether4
/ip address
add address=10.35.10.2/30 comment=WAN1-ISP-A interface=ether2 network=\
    10.35.10.0
add address=10.35.20.2/30 comment=WAN2-ISP-B interface=ether3 network=\
    10.35.20.0
add address=192.168.35.1/24 comment=Office-LAN-GW interface=ether4 network=\
    192.168.35.0
/routing table
add fib name=to-isp-a
add fib name=to-isp-b
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/ip firewall filter
add action=fasttrack-connection chain=forward comment=\
    SAFE-FASTTRACK-UNMARKED-ONLY connection-mark=no-mark connection-state=\
    established,related
add action=accept chain=forward comment=Accept-Est-Rel connection-state=\
    established,related
/ip firewall mangle
add action=accept chain=prerouting comment=Accept-WAN1-Subnet dst-address=\
    10.35.10.0/30 in-interface=ether4
add action=accept chain=prerouting comment=Accept-WAN2-Subnet dst-address=\
    10.35.20.0/30 in-interface=ether4
add action=mark-connection chain=prerouting comment=In-WAN1-Sticky \
    connection-mark=no-mark in-interface=ether2 new-connection-mark=\
    isp-a-conn
add action=mark-connection chain=prerouting comment=In-WAN2-Sticky \
    connection-mark=no-mark in-interface=ether3 new-connection-mark=\
    isp-b-conn
add action=mark-connection chain=prerouting comment=PCC-2-0-To-ISP-A \
    connection-mark=no-mark dst-address-type=!local in-interface=ether4 \
    new-connection-mark=isp-a-conn per-connection-classifier=\
    both-addresses:2/0
add action=mark-connection chain=prerouting comment=PCC-2-1-To-ISP-B \
    connection-mark=no-mark dst-address-type=!local in-interface=ether4 \
    new-connection-mark=isp-b-conn per-connection-classifier=\
    both-addresses:2/1
add action=mark-routing chain=prerouting comment=Route-To-ISP-A \
    connection-mark=isp-a-conn in-interface=ether4 new-routing-mark=to-isp-a \
    passthrough=no
add action=mark-routing chain=prerouting comment=Route-To-ISP-B \
    connection-mark=isp-b-conn in-interface=ether4 new-routing-mark=to-isp-b \
    passthrough=no
add action=mark-routing chain=output comment=Out-To-ISP-A connection-mark=\
    isp-a-conn new-routing-mark=to-isp-a passthrough=no
add action=mark-routing chain=output comment=Out-To-ISP-B connection-mark=\
    isp-b-conn new-routing-mark=to-isp-b passthrough=no
/ip firewall nat
add action=masquerade chain=srcnat comment=NAT-ISP-A out-interface=ether2
add action=masquerade chain=srcnat comment=NAT-ISP-B out-interface=ether3
/ip route
add comment=Canary-ISP-A dst-address=203.0.113.1/32 gateway=10.35.10.1 scope=\
    10 target-scope=10
add comment=Canary-ISP-B dst-address=203.0.113.2/32 gateway=10.35.20.1 scope=\
    10 target-scope=10
add check-gateway=ping comment=Main-Primary-ISP-A distance=1 dst-address=\
    0.0.0.0/0 gateway=203.0.113.1 scope=30 target-scope=11
add check-gateway=ping comment=Main-Backup-ISP-B distance=2 dst-address=\
    0.0.0.0/0 gateway=203.0.113.2 scope=30 target-scope=11
add check-gateway=ping comment=PCC-A-Primary distance=1 dst-address=0.0.0.0/0 \
    gateway=203.0.113.1 routing-table=to-isp-a scope=30 target-scope=11
add check-gateway=ping comment=PCC-A-Failover-To-B distance=2 dst-address=\
    0.0.0.0/0 gateway=203.0.113.2 routing-table=to-isp-a scope=30 \
    target-scope=11
add check-gateway=ping comment=PCC-B-Primary distance=1 dst-address=0.0.0.0/0 \
    gateway=203.0.113.2 routing-table=to-isp-b scope=30 target-scope=11
add check-gateway=ping comment=PCC-B-Failover-To-A distance=2 dst-address=\
    0.0.0.0/0 gateway=203.0.113.1 routing-table=to-isp-b scope=30 \
    target-scope=11
/system identity
set name=edge-rtr
/system keymat-provider
add disabled=yes key-size=0 name=default qkd-cache-size=0 qkd-certificate=*0 \
    type=qkd
