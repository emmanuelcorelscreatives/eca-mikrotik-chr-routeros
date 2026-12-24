# Stage 4 Capstone Solution — Hardened campus-sw (802.1Q Access, Trunk & AP Hybrid)
# Emmanuel Corels Academy (MikroTik CHR & RouterOS 7.25.3)

/interface/bridge/add name=br-sw vlan-filtering=yes comment="Access & Distribution Switch"

/interface/bridge/port/add bridge=br-sw interface=ether2 frame-types=admit-only-vlan-tagged ingress-filtering=yes comment="802.1Q Trunk to campus-gw"
/interface/bridge/port/add bridge=br-sw interface=ether3 pvid=10 frame-types=admit-only-untagged-and-priority-tagged ingress-filtering=yes comment="Corp Access (VLAN 10)"
/interface/bridge/port/add bridge=br-sw interface=ether4 pvid=20 frame-types=admit-only-untagged-and-priority-tagged ingress-filtering=yes comment="Guest Access (VLAN 20)"
/interface/bridge/port/add bridge=br-sw interface=ether5 pvid=30 frame-types=admit-only-untagged-and-priority-tagged ingress-filtering=yes comment="IoT Access (VLAN 30)"
/interface/bridge/port/add bridge=br-sw interface=ether6 pvid=99 frame-types=admit-all ingress-filtering=yes comment="AP Hybrid (PVID 99 + Tagged 10,20,30)"

/interface/bridge/vlan/add bridge=br-sw vlan-ids=10 tagged=ether2,ether6 untagged=ether3 comment="VLAN 10 Corporate"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=20 tagged=ether2,ether6 untagged=ether4 comment="VLAN 20 Guest"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=30 tagged=ether2,ether6 untagged=ether5 comment="VLAN 30 IoT"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=99 tagged=br-sw,ether2 untagged=ether6 comment="VLAN 99 Management"

/interface/vlan/add name=vlan99-mgmt interface=br-sw vlan-id=99
/ip/address/add address=10.99.99.2/24 interface=vlan99-mgmt comment="Switch Mgmt SVI"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.99.99.1 comment="Mgmt Default Route"
