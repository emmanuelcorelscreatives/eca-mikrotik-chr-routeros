# Lesson 30 — mgmt-jump RoMON & Management Jump Configuration
# RouterOS CHR 7.25.3 | Emmanuel Corels Academy
/interface/list/add name=MGMT
/interface/list/member/add list=MGMT interface=ether2
/ip/address/add address=10.30.0.2/24 interface=ether2 comment="MGMT-Jump-NIC"
/ip/route/add dst-address=203.0.113.0/30 gateway=10.30.0.1
/ip/route/add dst-address=198.51.100.0/24 gateway=10.30.0.1
/tool/romon/set enabled=yes secrets="CHANGE_ME_ROMON_SECRET"
/tool/romon/port/add interface=ether2 forbid=no comment="MGMT RoMON link"
# Verification:
# /tool/romon/discover duration=3
# /tool/romon/ping 52:54:00:30:02:03 count=3
