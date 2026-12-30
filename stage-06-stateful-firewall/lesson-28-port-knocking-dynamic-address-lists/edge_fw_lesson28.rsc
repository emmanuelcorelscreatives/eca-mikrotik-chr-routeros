# Lesson 28: Port Knocking & Dynamic Address Lists (RouterOS 7.25.3)
# Emmanuel Corels Academy — MikroTik CHR & RouterOS: From Basics to Advanced Networking
# Apply on edge-fw (ether1=MGMT, ether2=WAN 203.0.113.2/30, ether3=LAN 10.60.10.1/24)

# Static management LAN address list
/ip/firewall/address-list/add list=MGMT-LAN address=10.60.10.10 comment="Admin-Workstation"

# --- Part A: Baseline safe rules ---
/ip/firewall/filter/add chain=input in-interface=ether1 action=accept comment="Lab-Mgmt-Safe"
/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="Allow-Established-Related"
/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="Drop-Invalid"
/ip/firewall/filter/add chain=input in-interface=ether3 src-address-list=MGMT-LAN action=accept comment="Allow-LAN-Admin"

# --- Part B: 3-Stage SSH Brute-Force Trap (Highest Stage First!) ---
# (RouterOS v7 /ip/firewall/filter add-src-to-address-list automatically continues rule evaluation)
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 src-address-list=SSH-BLACKLIST action=drop log=yes log-prefix="SSH-BRUTE-DROP: " comment="Drop-SSH-Blacklist"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-3 action=add-src-to-address-list address-list=SSH-BLACKLIST address-list-timeout=1d comment="SSH-Stage3-to-Blacklist"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-2 action=add-src-to-address-list address-list=SSH-STAGE-3 address-list-timeout=1m comment="SSH-Stage2-to-Stage3"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-1 action=add-src-to-address-list address-list=SSH-STAGE-2 address-list-timeout=1m comment="SSH-Stage1-to-Stage2"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new action=add-src-to-address-list address-list=SSH-STAGE-1 address-list-timeout=1m comment="SSH-First-Attempt-Stage1"

# --- Part C: Stealth 3-Port Knocking Sequence (4101 -> 7202 -> 9303) ---
# Replace Part B WAN rules with Part C to hide SSH completely from WAN scanners:
# /ip/firewall/filter/add chain=input in-interface=ether2 src-address-list=SSH-BLACKLIST action=drop log=yes log-prefix="SSH-BRUTE-DROP: " comment="Drop-SSH-Blacklist"
# /ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=4101 action=add-src-to-address-list address-list=KNOCK-STAGE-1 address-list-timeout=15s comment="Port-Knock-Stage-1"
# /ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=7202 src-address-list=KNOCK-STAGE-1 action=add-src-to-address-list address-list=KNOCK-STAGE-2 address-list-timeout=15s comment="Port-Knock-Stage-2"
# /ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=9303 src-address-list=KNOCK-STAGE-2 action=add-src-to-address-list address-list=KNOCK-UNLOCKED address-list-timeout=15m log=yes log-prefix="KNOCK-UNLOCK: " comment="Port-Knock-Unlock-SSH"
# /ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 src-address-list=KNOCK-UNLOCKED action=accept comment="Allow-Knocked-SSH"
# /ip/firewall/filter/add chain=input in-interface=ether2 action=drop log=yes log-prefix="WAN-INPUT-DROP: " comment="Drop-All-Other-WAN"
