# Stage 4 Capstone Challenge — BROKEN campus-sw Baseline
# Emmanuel Corels Academy (MikroTik CHR & RouterOS 7.25.3)
# Bugs present:
#   1. VLAN 30 (IoT) missing from trunk bridge VLAN table -> IoT gets NO DHCP lease!
#   2. Access ports ether3/4/5 allow tagged frames (admit-all, ingress-filtering=no)!
#   3. AP hybrid port ether6 missing tagged VLANs 10, 20, 30!

/interface/bridge/add name=br-sw vlan-filtering=yes comment="Access & Distribution Switch"

/interface/bridge/port/add bridge=br-sw interface=ether2 comment="Trunk to campus-gw"
/interface/bridge/port/add bridge=br-sw interface=ether3 pvid=10 comment="Corp Access (unhardened)"
/interface/bridge/port/add bridge=br-sw interface=ether4 pvid=20 comment="Guest Access (unhardened)"
/interface/bridge/port/add bridge=br-sw interface=ether5 pvid=30 comment="IoT Access (unhardened)"
/interface/bridge/port/add bridge=br-sw interface=ether6 pvid=99 comment="AP Hybrid (broken)"

/interface/bridge/vlan/add bridge=br-sw vlan-ids=10 tagged=ether2 untagged=ether3 comment="VLAN 10 Corp"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=20 tagged=ether2 untagged=ether4 comment="VLAN 20 Guest"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=99 tagged=br-sw,ether2 untagged=ether6 comment="VLAN 99 Mgmt"

/interface/vlan/add name=vlan99-mgmt interface=br-sw vlan-id=99
/ip/address/add address=10.99.99.2/24 interface=vlan99-mgmt comment="Switch Mgmt SVI"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.99.99.1 comment="Mgmt Default Route"
