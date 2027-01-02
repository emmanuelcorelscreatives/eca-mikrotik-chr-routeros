# 2027-01-02 15:39:16 by RouterOS 7.25.3
# system id = 7sAXnPElyJB
#
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no
set [ find default-name=ether2 ] comment=Broadcast-Segment \
    disable-running-check=no
set [ find default-name=ether3 ] comment=PTP-To-r1 disable-running-check=no
set [ find default-name=ether4 ] comment=PTP-To-r3 disable-running-check=no
/ip address
add address=10.255.37.2 comment=Loopback interface=lo network=10.255.37.2
add address=10.37.123.2/24 comment=Broadcast-Segment interface=ether2 \
    network=10.37.123.0
add address=10.37.12.2/30 comment=PTP-To-r1 interface=ether3 network=\
    10.37.12.0
add address=10.37.23.2/30 comment=PTP-To-r3 interface=ether4 network=\
    10.37.23.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing ospf instance
add name=ospf-v2 router-id=10.255.37.2 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone cost=5 interfaces=ether2
add area=backbone interfaces=ether3 type=ptp
add area=backbone interfaces=ether4 type=ptp
add area=backbone interfaces=lo passive
/system identity
set name=r2
/system keymat-provider
add disabled=yes key-size=0 name=default qkd-cache-size=0 qkd-certificate=*0 \
    type=qkd
