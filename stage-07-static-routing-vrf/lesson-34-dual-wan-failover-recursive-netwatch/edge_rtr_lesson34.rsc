# 2026-12-31 13:31:23 by RouterOS 7.25.3
# system id = CFg/w9cQhQH
#
/interface bridge
add name=bridge-lan
/interface ethernet
set [ find default-name=ether1 ] disable-running-check=no
set [ find default-name=ether2 ] comment=WAN1-ISP-A disable-running-check=no
set [ find default-name=ether3 ] comment=WAN2-ISP-B disable-running-check=no
/ip address
add address=10.34.10.2/30 comment=WAN1-ISP-A interface=ether2 network=\
    10.34.10.0
add address=10.34.20.2/30 comment=WAN2-ISP-B interface=ether3 network=\
    10.34.20.0
add address=192.168.34.1/24 comment=Office-LAN-GW interface=bridge-lan \
    network=192.168.34.0
/ip dhcp-client
add add-default-route=no interface=ether1 name=client1
/ip route
add comment=WAN1-Netwatch distance=1 dst-address=0.0.0.0/0 gateway=10.34.10.1
add comment=WAN2-Netwatch distance=2 dst-address=0.0.0.0/0 gateway=10.34.20.1
add comment=NW-Probe-ISP-A distance=1 dst-address=203.0.113.11/32 gateway=\
    10.34.10.1
add blackhole comment=NW-Probe-Anti-Leak distance=254 dst-address=\
    203.0.113.11/32
/system identity
set name=edge-rtr
/tool netwatch
add comment=Monitor-ISP-A down-script="/ip/route/set [find where comment=\"WAN\
    1-Netwatch\"] distance=10; :log warning \"NETWATCH: ISP-A DOWN -> switched\
    \_to ISP-B\"" host=203.0.113.11 interval=3s packet-count=3 \
    packet-interval=200ms thr-loss-percent=85% timeout=1s type=icmp \
    up-script="/ip/route/set [find where comment=\"WAN1-Netwatch\"] distance=1\
    ; :log info \"NETWATCH: ISP-A UP -> restored primary\""
