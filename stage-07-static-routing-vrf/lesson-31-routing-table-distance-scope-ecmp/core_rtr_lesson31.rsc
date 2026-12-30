# Lesson 31 - core-rtr routing table anatomy (RouterOS 7.25.3)
/ip dhcp-client set [find] add-default-route=no
/interface bridge add name=bridge-lan
/ip address add address=10.31.0.1/24 interface=bridge-lan comment="LAN"
/ip address add address=10.31.12.1/30 interface=ether2 comment="Transit-A-to-gw-a"
/ip address add address=10.31.13.1/30 interface=ether3 comment="Transit-B-to-gw-b"

# Static route that fixes the "no route" failure
/ip route add dst-address=198.51.100.0/24 gateway=10.31.12.2 comment="Primary via gw-a"

# Floating backup: higher distance stays inactive until the primary gateway is unreachable
/ip route add dst-address=198.51.100.0/24 gateway=10.31.13.2 distance=2 comment="Backup via gw-b"

# Blackhole
/ip route add dst-address=192.0.2.0/24 blackhole comment="Blackhole TEST-NET-1"

# Recursive next hop: raise target-scope so the static route to 172.16.31.1 can resolve it
/ip route add dst-address=172.16.31.1/32 gateway=10.31.12.2 comment="Loopback reachable via gw-a"
/ip route add dst-address=203.0.113.0/24 gateway=172.16.31.1 target-scope=30 comment="Recursive via loopback"

# ECMP: equal distance on both routes
/ip route set [find comment="Backup via gw-b"] distance=1
/ip route print detail
