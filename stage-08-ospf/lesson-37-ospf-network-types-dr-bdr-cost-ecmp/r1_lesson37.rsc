# 2027-01-02 15:39:15 by RouterOS 7.25.3
# system id = 22Cozy6BAjC
#
/interface ethernet
set [ find default-name=ether4 ] comment=PTP-To-r3 disable-running-check=no \
    name=ether1
set [ find default-name=ether1 ] disable-running-check=no name=ether2
set [ find default-name=ether2 ] comment=Broadcast-Segment \
    disable-running-check=no name=ether3
set [ find default-name=ether3 ] comment=PTP-To-r2 disable-running-check=no \
    name=ether4
/ip address
add address=10.255.37.1 comment=Loopback interface=lo network=10.255.37.1
add address=10.37.123.1/24 comment=Broadcast-Segment interface=ether2 \
    network=10.37.123.0
add address=10.37.12.1/30 comment=PTP-To-r2 interface=ether3 network=\
    10.37.12.0
add address=10.37.13.1/30 comment=PTP-To-r3 interface=ether4 network=\
    10.37.13.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing ospf instance
add name=ospf-v2 router-id=10.255.37.1 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone cost=5 interfaces=ether2 priority=200
add area=backbone interfaces=ether3 type=ptp
add area=backbone cost=2 interfaces=ether4 type=ptp
add area=backbone interfaces=lo passive
/system identity
set name=r1
/system keymat-provider
add disabled=yes key-size=0 name=default qkd-cache-size=0 qkd-certificate=*0 \
    type=qkd
