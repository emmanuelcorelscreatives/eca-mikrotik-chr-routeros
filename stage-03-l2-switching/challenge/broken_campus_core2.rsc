# Stage 3 Challenge — Broken Baseline: core-2
/system/identity/set name=core-2
/interface/bridge/add name=br-campus protocol-mode=rstp priority=0x8000 auto-mac=no admin-mac=02:15:00:00:00:02 dhcp-snooping=no igmp-snooping=no
/interface/bridge/port/add bridge=br-campus interface=ether2
/interface/bridge/port/add bridge=br-campus interface=ether3
/interface/bridge/port/add bridge=br-campus interface=ether4
/ip/address/add address=10.15.0.2/24 interface=br-campus
