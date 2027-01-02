# 2027-01-02 19:10:20 by RouterOS 7.25.3
#
/interface ethernet
set [ find default-name=ether3 ] disable-running-check=no name=ether1
set [ find default-name=ether1 ] comment=To-r1 disable-running-check=no name=\
    ether2
set [ find default-name=ether2 ] comment=To-r3 disable-running-check=no name=\
    ether3
/ip address
add address=10.255.39.2 comment=Loopback interface=lo network=10.255.39.2
add address=10.39.12.2/30 comment=To-r1 interface=ether2 network=10.39.12.0
add address=10.39.23.1/30 comment=To-r3 interface=ether3 network=10.39.23.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing ospf instance
add name=ospf-v2 router-id=10.255.39.2 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone auth=sha256 auth-id=1 interfaces=ether2 type=ptp
add area=backbone auth=sha256 auth-id=1 interfaces=ether3 type=ptp
add area=backbone interfaces=lo passive
/system identity
set name=r2
