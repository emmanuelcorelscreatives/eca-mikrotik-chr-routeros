# Stage 6 Finale Challenge — Starting State (Intentionally Exposed edge-fw)
# Your mission: Harden management plane + build unified L26-L30 firewall!
/interface/list/add name=WAN
/interface/list/add name=MGMT
/interface/list/member/add list=WAN interface=ether2
/interface/list/member/add list=MGMT interface=ether3
/interface/list/member/add list=MGMT interface=ether1
/ip/address/add address=203.0.113.2/30 interface=ether2 comment="WAN-Uplink"
/ip/address/add address=10.30.0.1/24 interface=ether3 comment="Trusted-MGMT-LAN"
/ip/route/add dst-address=198.51.100.0/24 gateway=203.0.113.1
# Exposed defaults to fix:
/ip/service/set telnet,ftp,www,api,winbox,ssh disabled=no address=""
/ip/neighbor/discovery-settings/set discover-interface-list=all
/tool/mac-server/set allowed-interface-list=all
/tool/mac-server/mac-winbox/set allowed-interface-list=all
/tool/mac-server/ping/set enabled=yes
/ip/ssh/set strong-crypto=no
