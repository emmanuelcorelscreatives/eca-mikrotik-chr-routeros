# 2027-01-02 17:16:26 by RouterOS 7.25.3
# system id = SwrNuzzFy/F
#
/interface bridge
add comment=Area1-LAN-0 name=lan0
add comment=Area1-LAN-1 name=lan1
add comment=Area1-LAN-2 name=lan2
add comment=Area1-LAN-3 name=lan3
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no
set [ find default-name=ether2 ] comment=Area1-To-r2-ABR \
    disable-running-check=no
/ip address
add address=10.255.38.3 comment=Loopback interface=lo network=10.255.38.3
add address=10.38.23.2/30 comment=Area1-To-r2-ABR interface=ether2 network=\
    10.38.23.0
add address=10.38.1.1/24 comment=Area1-LAN-0 interface=lan0 network=10.38.1.0
add address=10.38.2.1/24 comment=Area1-LAN-1 interface=lan1 network=10.38.2.0
add address=10.38.3.1/24 comment=Area1-LAN-2 interface=lan2 network=10.38.3.0
add address=10.38.4.1/24 comment=Area1-LAN-3 interface=lan3 network=10.38.4.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/ip route
add blackhole comment=Branch-External-Net dst-address=192.168.38.0/24
/routing ospf instance
add name=ospf-v2 redistribute=static router-id=10.255.38.3 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.1 instance=ospf-v2 name=area1 type=nssa
/routing ospf interface-template
add area=area1 interfaces=ether2 type=ptp
add area=area1 interfaces=lo passive
add area=area1 interfaces=lan0 passive
add area=area1 interfaces=lan1 passive
add area=area1 interfaces=lan2 passive
add area=area1 interfaces=lan3 passive
/system identity
set name=r3
