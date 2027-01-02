# 2027-01-02 12:46:52 by RouterOS 7.25.3
# system id = 2XqwnqybqgF
#
/interface ethernet
set [ find default-name=ether3 ] comment=To-r3 disable-running-check=no name=\
    ether1
set [ find default-name=ether1 ] disable-running-check=no name=ether2
set [ find default-name=ether2 ] comment=To-r1 disable-running-check=no name=\
    ether3
set [ find default-name=ether4 ] comment=LAN disable-running-check=no
/ip address
add address=10.255.36.2 comment=Loopback interface=lo network=10.255.36.2
add address=10.36.12.2/30 comment=To-r1 interface=ether2 network=10.36.12.0
add address=10.36.23.1/30 comment=To-r3 interface=ether3 network=10.36.23.0
add address=192.168.37.1/24 comment=LAN interface=ether4 network=192.168.37.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing ospf instance
add name=ospf-v2 router-id=10.255.36.2 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone interfaces=ether2,ether3
add area=backbone interfaces=lo,ether4 passive
/system identity
set name=r2
