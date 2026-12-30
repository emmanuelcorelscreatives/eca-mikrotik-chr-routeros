# Lesson 27 — Building Production Input & Forward Chains with Address Lists
# Target: edge-fw (CHR 7.25.3). ether1 = MGMT (QEMU management), ether2 = WAN 203.0.113.2/30, ether3 = LAN 10.60.10.1/24
# Add management allow rules BEFORE the final drop rule. Use Safe Mode (Ctrl-X) on remote production routers.

# 1. Interface Lists
/interface/list/add name=WAN
/interface/list/add name=LAN
/interface/list/add name=MGMT
/interface/list/member/add list=MGMT interface=ether1
/interface/list/member/add list=WAN interface=ether2
/interface/list/member/add list=LAN interface=ether3

# 2. Address Lists
/ip/firewall/address-list/add list=MGMT-ADMINS address=10.60.10.10 comment="Ops Admin Workstation"
/ip/firewall/address-list/add list=LAN-SUBNETS address=10.60.10.0/24 comment="Trusted Internal LAN"
/ip/firewall/address-list/add list=BLOCKED-HOSTS address=198.51.100.99 comment="Blocked External Target"

# 3. INPUT chain (protects the router itself), top to bottom
/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="IN-01: Accept established/related/untracked"
/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="IN-02: Drop invalid packets"
/ip/firewall/filter/add chain=input in-interface-list=MGMT action=accept comment="IN-03: Accept out-of-band MGMT port"
/ip/firewall/filter/add chain=input protocol=icmp action=accept comment="IN-04: Accept ICMP diagnostics"
/ip/firewall/filter/add chain=input in-interface-list=LAN src-address-list=MGMT-ADMINS protocol=tcp dst-port=22,80,8291 action=accept comment="IN-05: Accept SSH/WebFig/WinBox from MGMT-ADMINS"
/ip/firewall/filter/add chain=input in-interface-list=LAN protocol=udp dst-port=53 action=accept comment="IN-06: Accept LAN DNS (UDP/53)"
/ip/firewall/filter/add chain=input action=drop log=yes log-prefix="INPUT-DROP: " comment="IN-07: Default-deny all other input"

# 4. FORWARD chain (protects transit traffic). Note: hw-offload is not accepted on CHR 7.25.3.
/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection comment="FWD-01: FastTrack established/related"
/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="FWD-02: Accept established/related/untracked"
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="FWD-03: Drop invalid forward packets"
/ip/firewall/filter/add chain=forward in-interface-list=LAN dst-address-list=BLOCKED-HOSTS action=drop log=yes log-prefix="EGRESS-BLOCK: " comment="FWD-04: Block LAN egress to BLOCKED-HOSTS"
/ip/firewall/filter/add chain=forward in-interface-list=LAN out-interface-list=WAN src-address-list=LAN-SUBNETS action=accept comment="FWD-05: Allow trusted LAN-SUBNETS to WAN"
/ip/firewall/filter/add chain=forward in-interface-list=WAN connection-nat-state=dstnat action=accept comment="FWD-06: Allow explicit DST-NAT port forwards"
/ip/firewall/filter/add chain=forward action=drop log=yes log-prefix="FWD-DROP: " comment="FWD-07: Default-deny all other forward traffic"

# 5. Temporary maintenance access without editing rules (auto-expires after 5 minutes)
/ip/firewall/address-list/add list=MGMT-ADMINS address=10.60.10.50 timeout=5m comment="Temp Maintenance Access"
