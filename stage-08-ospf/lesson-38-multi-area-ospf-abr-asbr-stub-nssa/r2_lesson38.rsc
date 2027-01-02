# 2027-01-02 17:16:25 by RouterOS 7.25.3
# system id = stt6hQJsSxL
#
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no
set [ find default-name=ether2 ] comment=Backbone-To-r1 \
    disable-running-check=no
set [ find default-name=ether3 ] comment=Area1-To-r3 disable-running-check=no
/ip address
add address=10.255.38.2 comment=Loopback interface=lo network=10.255.38.2
add address=10.38.12.2/30 comment=Backbone-To-r1 interface=ether2 network=\
    10.38.12.0
add address=10.38.23.1/30 comment=Area1-To-r3 interface=ether3 network=\
    10.38.23.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/routing ospf instance
add name=ospf-v2 router-id=10.255.38.2 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
add area-id=0.0.0.1 default-cost=10 instance=ospf-v2 name=area1 \
    nssa-translator=yes type=nssa
/routing ospf interface-template
add area=backbone interfaces=ether2 type=ptp
add area=area1 interfaces=ether3 type=ptp
add area=backbone interfaces=lo passive
/system identity
set name=r2
