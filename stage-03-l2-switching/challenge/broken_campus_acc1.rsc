# Stage 3 Challenge — Broken Baseline: acc-1 (Lowest MAC hijacks RSTP Root!)
/system/identity/set name=acc-1
/interface/bridge/add name=br-campus protocol-mode=rstp priority=0x8000 auto-mac=no admin-mac=02:00:00:15:00:01 dhcp-snooping=no igmp-snooping=no
/interface/bridge/port/add bridge=br-campus interface=ether2
/interface/bridge/port/add bridge=br-campus interface=ether3
/interface/bridge/port/add bridge=br-campus interface=ether4
/ip/address/add address=10.15.0.10/24 interface=br-campus
