# 2027-01-02 12:46:47 by RouterOS 7.25.3
# system id = D4z3OjSgOAO
#
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no
set [ find default-name=ether2 ] comment=To-r2 disable-running-check=no
set [ find default-name=ether3 ] comment=To-r3 disable-running-check=no
set [ find default-name=ether4 ] comment=LAN disable-running-check=no
/ip address
add address=10.255.36.1 comment=Loopback interface=lo network=10.255.36.1
add address=10.36.12.1/30 comment=To-r2 interface=ether2 network=10.36.12.0
add address=10.36.13.1/30 comment=To-r3 interface=ether3 network=10.36.13.0
add address=192.168.36.1/24 comment=LAN interface=ether4 network=192.168.36.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing ospf instance
add name=ospf-v2 router-id=10.255.36.1 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone interfaces=ether2,ether3
add area=backbone interfaces=lo,ether4 passive
/system identity
set name=r1
