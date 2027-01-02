# 2027-01-02 19:10:22 by RouterOS 7.25.3
#
/interface bridge
add comment=LAN-Passive-Demo name=lan0
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no
set [ find default-name=ether2 ] comment=To-r2 disable-running-check=no
set [ find default-name=ether3 ] comment=Direct-To-r1 disable-running-check=\
    no
/ip address
add address=10.255.39.3 comment=Loopback interface=lo network=10.255.39.3
add address=10.39.23.2/30 comment=To-r2 interface=ether2 network=10.39.23.0
add address=10.39.13.2/30 comment=Direct-To-r1 interface=ether3 network=\
    10.39.13.0
add address=192.168.39.1/24 comment=LAN-Passive-Demo interface=lan0 network=\
    192.168.39.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing bfd configuration
add interfaces=ether3 min-rx=150ms min-tx=150ms multiplier=3
/routing ospf instance
add name=ospf-v2 router-id=10.255.39.3 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone auth=sha256 auth-id=1 interfaces=ether2 type=ptp
add area=backbone auth=sha256 auth-id=1 interfaces=ether3 type=ptp use-bfd=\
    yes
add area=backbone interfaces=lo,lan0 passive
/system identity
set name=r3
