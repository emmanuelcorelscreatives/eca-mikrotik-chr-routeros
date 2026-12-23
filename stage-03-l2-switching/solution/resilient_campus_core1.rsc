# Stage 3 Solution — Resilient Campus Core: core-1
/interface/bridge/port/remove [find where interface=ether2 or interface=ether3]
/interface/bonding/add name=bond-core slaves=ether2,ether3 mode=802.3ad lacp-rate=1sec transmit-hash-policy=layer-2-and-3
/interface/bridge/port/add bridge=br-campus interface=bond-core trusted=yes
/interface/bridge/set br-campus priority=0x1000 dhcp-snooping=yes igmp-snooping=yes multicast-querier=yes
/interface/bridge/port/set [find where interface=ether4] trusted=yes
