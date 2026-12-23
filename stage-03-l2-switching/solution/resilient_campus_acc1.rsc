# Stage 3 Solution — Hardened Floor Access Switch: acc-1
/interface/bridge/set br-campus priority=0x8000 dhcp-snooping=yes igmp-snooping=yes
/interface/bridge/port/set [find where interface=ether2] trusted=yes
/interface/bridge/port/set [find where interface=ether3] trusted=yes
/interface/bridge/port/set [find where interface=ether4] trusted=no horizon=1 edge=yes bpdu-guard=yes
