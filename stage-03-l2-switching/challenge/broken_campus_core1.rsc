# Stage 3 Challenge — Broken Baseline: core-1
/system/identity/set name=core-1
/interface/bridge/add name=br-campus protocol-mode=rstp priority=0x8000 auto-mac=no admin-mac=02:15:00:00:00:01 dhcp-snooping=no igmp-snooping=no
/interface/bridge/port/add bridge=br-campus interface=ether2
/interface/bridge/port/add bridge=br-campus interface=ether3
/interface/bridge/port/add bridge=br-campus interface=ether4
/ip/address/add address=10.15.0.1/24 interface=br-campus
/ip/pool/add name=campus-pool ranges=10.15.0.100-10.15.0.200
/ip/dhcp-server/add name=campus-dhcp interface=br-campus address-pool=campus-pool disabled=no
/ip/dhcp-server/network/add address=10.15.0.0/24 gateway=10.15.0.1 dns-server=10.15.0.1
