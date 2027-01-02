# 2027-01-02 19:10:19 by RouterOS 7.25.3
#
/interface ethernet
set [ find default-name=ether3 ] disable-running-check=no name=ether1
set [ find default-name=ether1 ] comment=To-r2 disable-running-check=no name=\
    ether2
set [ find default-name=ether2 ] comment=Direct-To-r3 disable-running-check=\
    no name=ether3
/ip address
add address=10.255.39.1 comment=Loopback interface=lo network=10.255.39.1
add address=10.39.12.1/30 comment=To-r2 interface=ether2 network=10.39.12.0
add address=10.39.13.1/30 comment=Direct-To-r3 interface=ether3 network=\
    10.39.13.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing bfd configuration
add interfaces=ether3 min-rx=150ms min-tx=150ms multiplier=3
/routing ospf instance
add name=ospf-v2 router-id=10.255.39.1 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone auth=sha256 auth-id=1 interfaces=ether2 type=ptp
add area=backbone auth=sha256 auth-id=1 interfaces=ether3 type=ptp use-bfd=\
    yes
add area=backbone interfaces=lo passive
/system identity
set name=r1
