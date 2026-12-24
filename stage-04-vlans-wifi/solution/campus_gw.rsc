# Stage 4 Capstone Solution — Hardened campus-gw
# Inter-VLAN Routing + DHCP + NAT + Stateful L3 Isolation + Hardened CAPsMAN v7
# Emmanuel Corels Academy (MikroTik CHR & RouterOS 7.25.3)

/interface/bridge/add name=br-campus vlan-filtering=yes comment="Core Campus Bridge"
/interface/bridge/port/add bridge=br-campus interface=ether2 frame-types=admit-only-vlan-tagged ingress-filtering=yes comment="802.1Q Trunk to campus-sw"

/interface/bridge/vlan/add bridge=br-campus vlan-ids=10 tagged=br-campus,ether2 comment="VLAN 10 Corporate"
/interface/bridge/vlan/add bridge=br-campus vlan-ids=20 tagged=br-campus,ether2 comment="VLAN 20 Guest"
/interface/bridge/vlan/add bridge=br-campus vlan-ids=30 tagged=br-campus,ether2 comment="VLAN 30 IoT"
/interface/bridge/vlan/add bridge=br-campus vlan-ids=99 tagged=br-campus,ether2 comment="VLAN 99 Management"

/interface/vlan/add name=vlan10-corp  interface=br-campus vlan-id=10
/interface/vlan/add name=vlan20-guest interface=br-campus vlan-id=20
/interface/vlan/add name=vlan30-iot   interface=br-campus vlan-id=30
/interface/vlan/add name=vlan99-mgmt  interface=br-campus vlan-id=99

/ip/address/add address=10.10.10.1/24 interface=vlan10-corp  comment="Corp GW"
/ip/address/add address=10.20.20.1/24 interface=vlan20-guest comment="Guest GW"
/ip/address/add address=10.30.30.1/24 interface=vlan30-iot   comment="IoT GW"
/ip/address/add address=10.99.99.1/24 interface=vlan99-mgmt  comment="Mgmt GW"

/ip/pool/add name=pool-corp  ranges=10.10.10.100-10.10.10.199
/ip/pool/add name=pool-guest ranges=10.20.20.100-10.20.20.199
/ip/pool/add name=pool-iot   ranges=10.30.30.100-10.30.30.199

/ip/dhcp-server/add name=dhcp-corp  interface=vlan10-corp  address-pool=pool-corp  disabled=no
/ip/dhcp-server/add name=dhcp-guest interface=vlan20-guest address-pool=pool-guest disabled=no
/ip/dhcp-server/add name=dhcp-iot   interface=vlan30-iot   address-pool=pool-iot   disabled=no

/ip/dhcp-server/network/add address=10.10.10.0/24 gateway=10.10.10.1 dns-server=10.10.10.1
/ip/dhcp-server/network/add address=10.20.20.0/24 gateway=10.20.20.1 dns-server=10.20.20.1
/ip/dhcp-server/network/add address=10.30.30.0/24 gateway=10.30.30.1 dns-server=10.30.30.1

/interface/list/add name=WAN
/interface/list/add name=MGMT
/interface/list/add name=CORP
/interface/list/add name=UNTRUSTED
/interface/list/add name=ALL-VLANS

/interface/list/member/add list=WAN       interface=ether1
/interface/list/member/add list=MGMT      interface=vlan99-mgmt
/interface/list/member/add list=CORP      interface=vlan10-corp
/interface/list/member/add list=UNTRUSTED interface=vlan20-guest
/interface/list/member/add list=UNTRUSTED interface=vlan30-iot
/interface/list/member/add list=ALL-VLANS interface=vlan10-corp
/interface/list/member/add list=ALL-VLANS interface=vlan20-guest
/interface/list/member/add list=ALL-VLANS interface=vlan30-iot
/interface/list/member/add list=ALL-VLANS interface=vlan99-mgmt

/ip/firewall/nat/add chain=srcnat out-interface-list=WAN action=masquerade comment="Campus Uplink NAT"

# --- Stateful L3 Firewall: INPUT Chain ---
/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="Accept established/related"
/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="Drop invalid"
/ip/firewall/filter/add chain=input in-interface=ether1 action=accept comment="Allow Lab OOB SSH/WebFig"
/ip/firewall/filter/add chain=input in-interface-list=MGMT action=accept comment="Allow VLAN 99 Mgmt & CAPsMAN"
/ip/firewall/filter/add chain=input in-interface-list=ALL-VLANS protocol=udp dst-port=53,67 action=accept comment="Allow VLAN DNS & DHCP"
/ip/firewall/filter/add chain=input in-interface-list=ALL-VLANS protocol=icmp action=accept comment="Allow Gateway ICMP"
/ip/firewall/filter/add chain=input in-interface-list=UNTRUSTED action=drop comment="Drop Guest/IoT -> Router Mgmt"
/ip/firewall/filter/add chain=input action=drop comment="Default Drop Input"

# --- Stateful L3 Firewall: FORWARD Chain ---
/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="Accept established/related"
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="Drop invalid"
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=CORP action=drop comment="Block Guest/IoT -> Corp"
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=MGMT action=drop comment="Block Guest/IoT -> Mgmt"
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=UNTRUSTED action=drop comment="Isolate Guest <-> IoT"
/ip/firewall/filter/add chain=forward in-interface-list=CORP out-interface-list=WAN action=accept comment="Allow Corp -> Internet"
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=WAN action=accept comment="Allow Guest/IoT -> Internet"
/ip/firewall/filter/add chain=forward in-interface-list=MGMT action=accept comment="Allow Mgmt -> Campus"
/ip/firewall/filter/add chain=forward action=drop comment="Default Drop Inter-VLAN"

# --- Native RouterOS v7 CAPsMAN (wifi-qcom modular layers) ---
/interface/wifi/security/add name=sec-corp  authentication-types=wpa2-psk,wpa3-psk passphrase="CorpCampusKey2026!" ft=yes ft-over-ds=yes
/interface/wifi/security/add name=sec-guest authentication-types=wpa2-psk,wpa3-psk passphrase="GuestWiFiKey2026!"
/interface/wifi/security/add name=sec-iot   authentication-types=wpa2-psk          passphrase="IoTSensorKey2026!"

/interface/wifi/channel/add name=ch-2g band=2ghz-ax frequency=2412,2437,2462 width=20mhz
/interface/wifi/channel/add name=ch-5g band=5ghz-ax width=20/40/80mhz

/interface/wifi/datapath/add name=dp-corp  bridge=br-campus vlan-id=10
/interface/wifi/datapath/add name=dp-guest bridge=br-campus vlan-id=20 client-isolation=yes
/interface/wifi/datapath/add name=dp-iot   bridge=br-campus vlan-id=30 client-isolation=yes

/interface/wifi/configuration/add name=cfg-corp  ssid="ECA-Corp"  country="United States" security=sec-corp  datapath=dp-corp
/interface/wifi/configuration/add name=cfg-guest ssid="ECA-Guest" country="United States" security=sec-guest datapath=dp-guest
/interface/wifi/configuration/add name=cfg-iot   ssid="ECA-IoT"   country="United States" security=sec-iot   datapath=dp-iot

/interface/wifi/provisioning/add action=create-dynamic-enabled supported-bands=5ghz-ax master-configuration=cfg-corp slave-configurations=cfg-guest,cfg-iot common-name-regexp="" comment="5GHz Multi-SSID"
/interface/wifi/provisioning/add action=create-dynamic-enabled supported-bands=2ghz-ax master-configuration=cfg-corp slave-configurations=cfg-guest,cfg-iot common-name-regexp="" comment="2.4GHz Multi-SSID"

/interface/wifi/capsman/set enabled=yes interfaces=vlan99-mgmt ca-certificate=auto certificate=auto upgrade-policy=suggest-same-version
