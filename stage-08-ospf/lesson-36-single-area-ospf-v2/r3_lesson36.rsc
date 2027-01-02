# 2027-01-02 12:46:57 by RouterOS 7.25.3
# system id = sHhesJwZuUA
#
/interface ethernet
set [ find default-name=ether2 ] comment=To-r1 disable-running-check=no name=\
    ether1
set [ find default-name=ether1 ] disable-running-check=no name=ether2
set [ find default-name=ether3 ] comment=To-r2 disable-running-check=no
set [ find default-name=ether4 ] comment=LAN disable-running-check=no
/ip address
add address=10.255.36.3 comment=Loopback interface=lo network=10.255.36.3
add address=10.36.13.2/30 comment=To-r1 interface=ether2 network=10.36.13.0
add address=10.36.23.2/30 comment=To-r2 interface=ether3 network=10.36.23.0
add address=192.168.38.1/24 comment=LAN interface=ether4 network=192.168.38.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing ospf instance
add name=ospf-v2 router-id=10.255.36.3 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone interfaces=ether2,ether3
add area=backbone interfaces=lo,ether4 passive
add area=backbone comment=by-network networks=10.36.23.0/30
/system identity
set name=r3
