# 2027-01-02 17:16:23 by RouterOS 7.25.3
# system id = F5P+j63EQEL
#
/interface ethernet
set [ find default-name=ether2 ] comment=Backbone-To-r2-ABR \
    disable-running-check=no name=ether1
set [ find default-name=ether1 ] disable-running-check=no name=ether2
/ip address
add address=10.255.38.1 comment=Loopback interface=lo network=10.255.38.1
add address=10.38.12.1/30 comment=Backbone-To-r2-ABR interface=ether2 \
    network=10.38.12.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/ip route
add blackhole comment=External-Net-A dst-address=172.16.38.0/24
add blackhole comment=External-Net-B dst-address=172.16.39.0/24
/routing filter rule
add chain=ospf-out rule=\
    "set ospf-ext-type type2; set ospf-ext-metric 50; accept"
/routing ospf instance
add name=ospf-v2 out-filter-chain=ospf-out redistribute=static router-id=\
    10.255.38.1 version=2 vrf=main
/routing ospf area
add area-id=0.0.0.0 instance=ospf-v2 name=backbone type=default
/routing ospf interface-template
add area=backbone interfaces=ether2 type=ptp
add area=backbone interfaces=lo passive
/system identity
set name=r1
