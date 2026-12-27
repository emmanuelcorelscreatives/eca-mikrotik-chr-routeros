# MikroTik CHR & RouterOS v7 — Commands, Configs & Line-by-Line Walkthrough Guide

> **How to use this guide:** Every RouterOS v7 command, `.rsc` configuration block, and verification command below is extracted directly from the published hands-on lab solutions in this repository (Stages 1–5, Lessons 1–25) and is **100% copy-pasteable**. Each configuration includes a **Line-by-Line "How It Actually Works"** breakdown explaining *why* every parameter and rule order matters in production. *(Note: Stages 6+ will be appended as those stages are published to the course repository.)*

**Course Repository:** https://github.com/emmanuelcorelscreatives/eca-mikrotik-chr-routeros  
**Udemy Course ID:** `7396469`

---

## Stage 1 — Networking Fundamentals, Hardware Sizing & MikroTik CHR Licensing

### Copy-Pasteable Audit & Verification Commands
```bash
# Run the Stage 1 platform right-sizing audit against the fixed 3-site topology
cd stage-01-foundations/solution
bash verify_solution.sh

# Directly run the Python audit script against any custom topology JSON
python3 ../challenge/platform_audit_lab.py --config fixed_topology.json
```

### Line-by-Line: Platform & License Sizing Rules
| Platform / License | Throughput Reality & Why It Matters |
|---|---|
| **CRS326-24G-2S+** (Cloud Router Switch) | Dedicated switch ASIC delivers wire-speed **Layer 2 switching** (~14 Gbps at ~6% CPU), but its modest CPU caps **Layer 3 stateful routing** at ~260 Mbps. Never deploy a CRS as a multi-gigabit L3 firewall/core router. |
| **CCR2004-16G-2S+** (Cloud Core Router) | Purpose-built multi-core L3 router (RouterOS Level 6 included) sustaining ~6,400 Mbps routed/firewalled throughput (~28% CPU at 1,800 Mbps). |
| **CHR Free vs CHR P1** | CHR Free unlocks **100% of RouterOS features** (BGP, WireGuard, Firewall) for labbing, but hard-caps every interface at **1 Mbps**. Perpetual **CHR P1** (~$45) raises the cap to **1 Gbps per interface** (ideal for 850 Mbps cloud VPN nodes without overpaying for P10). |

---

## Stage 2 — Deploying CHR & RouterOS v7 Administration (`stage02_hardened.rsc`)

### Copy-Pasteable Hardened Baseline Configuration
```routeros
# Identity, DNS & Management Subnet Address List
/system identity set name=chr-edge-01
/ip dns set servers=1.1.1.1,8.8.8.8
/ip firewall address-list add list=mgmt-nets address=10.0.2.0/24 comment="Lab management subnet"

# 1. RBAC: Least-privilege audit group + named full admin + disable default admin
/user group add name=ops-audit policy=ssh,read,test,web,winbox
/user add name=audit-ro group=ops-audit password="AuditRead2026!" address=10.0.2.0/24
/user add name=corels-ops group=full password="CorelsOps2026!" address=10.0.2.0/24
/user disable admin

# 2. Clock & NTP Client
/system clock set time-zone-name=Africa/Lagos
/system ntp client set enabled=yes
/system ntp client servers add address=time.cloudflare.com
/system ntp client servers add address=pool.ntp.org

# 3. Remote Syslog Forwarding (UDP 5140 -> lab host 10.0.2.2)
/system logging action set remote remote=10.0.2.2 remote-port=5140
/system logging add topics=account,info action=remote
/system logging add topics=system,info action=remote

# 4. IP Cloud DDNS
/ip cloud set ddns-enabled=yes
```

### Line-by-Line: How Each Hardening Line Works
| RouterOS Command | Why It Works & Security Impact |
|---|---|
| `/user group add name=ops-audit policy=ssh,read,test,web,winbox` | Grants read-only inspection and diagnostic (`ping`/`traceroute`) rights without `write`, `policy`, or `sensitive` permissions — preventing accidental or malicious config changes. |
| `address=10.0.2.0/24` on `/user add` | Restricts login acceptance for that user at the RouterOS auth layer strictly to the management subnet even before firewall rules run. |
| `/user disable admin` | Eliminates the #1 credential-stuffing target on MikroTik routers; always create and verify your named `full` admin *before* disabling `admin`. |
| `/system ntp client set enabled=yes` | Accurate timestamps are mandatory for TLS certificate validation, WireGuard handshakes, and correlating remote syslog events. |
| `topics=account,info action=remote` | Ships every login, logout, and config-change audit event off-box to an immutable syslog collector (`10.0.2.2:5140`). |

---

## Stage 3 — Layer 2 Switching, 802.3ad LACP Bonding, RSTP & Access Port Security

### Copy-Pasteable Core Switch Config (`resilient_campus_core1.rsc`)
```routeros
# Remove standalone inter-core bridge ports before bonding
/interface/bridge/port/remove [find where interface=ether2 or interface=ether3]

# Create 802.3ad LACP link aggregation trunk between core-1 and core-2
/interface/bonding/add name=bond-core slaves=ether2,ether3 mode=802.3ad lacp-rate=1sec transmit-hash-policy=layer-2-and-3
/interface/bridge/port/add bridge=br-campus interface=bond-core trusted=yes

# Deterministic RSTP Root Bridge + DHCP/IGMP Snooping + Multicast Querier
/interface/bridge/set br-campus priority=0x1000 dhcp-snooping=yes igmp-snooping=yes multicast-querier=yes
/interface/bridge/port/set [find where interface=ether4] trusted=yes
```

### Copy-Pasteable Floor Access Switch Config (`resilient_campus_acc1.rsc`)
```routeros
# Keep access switch at default priority (0x8000) so it never steals RSTP root
/interface/bridge/set br-campus priority=0x8000 dhcp-snooping=yes igmp-snooping=yes

# Trust uplinks to core-1 and core-2; lock down client-facing access port
/interface/bridge/port/set [find where interface=ether2] trusted=yes
/interface/bridge/port/set [find where interface=ether3] trusted=yes
/interface/bridge/port/set [find where interface=ether4] trusted=no horizon=1 edge=yes bpdu-guard=yes
```

### Line-by-Line: How Campus L2 Resilience & Defense Work
| Parameter | What It Does & Why It Matters |
|---|---|
| `mode=802.3ad lacp-rate=1sec` | Actively negotiates dynamic LACP link aggregation with 1-second fast keepalives so a cut fiber fails over in ~3 seconds instead of 90 seconds. |
| `transmit-hash-policy=layer-2-and-3` | Balances outbound flows across both physical links using MAC + IP hashes so multiple clients don't pile onto a single slave interface. |
| `priority=0x1000` (core-1) vs `0x8000` (acc-1) | Lowest Bridge Priority wins RSTP Root election; explicitly setting `0x1000` on `core-1` prevents a rogue or floor switch from hijacking the spanning-tree root and dragging all campus traffic through a slow access link. |
| `dhcp-snooping=yes` + `trusted=no` on access ports | Drops rogue DHCP Offer/ACK packets from user ports while permitting legitimate DHCP replies only from `trusted=yes` uplinks. |
| `horizon=1` | Split-horizon port isolation: two ports sharing the same horizon value cannot forward L2 frames directly to each other (blocks client-to-client lateral movement). |
| `edge=yes bpdu-guard=yes` | Transitions access ports straight to Forwarding (no 30s STP delay) and immediately err-disables the port if a user plugs in an unauthorized switch sending BPDUs. |

---

## Stage 4 — 802.1Q VLANs, Inter-VLAN Firewall & RouterOS v7 CAPsMAN (`wifi-qcom`)

### Copy-Pasteable Campus Switch Config (`campus_sw.rsc`)
```routeros
/interface/bridge/add name=br-sw vlan-filtering=yes comment="Access & Distribution Switch"

# Trunk uplink, untagged access ports, and AP hybrid port (untagged Mgmt 99 + tagged SSIDs 10,20,30)
/interface/bridge/port/add bridge=br-sw interface=ether2 frame-types=admit-only-vlan-tagged ingress-filtering=yes comment="802.1Q Trunk to campus-gw"
/interface/bridge/port/add bridge=br-sw interface=ether3 pvid=10 frame-types=admit-only-untagged-and-priority-tagged ingress-filtering=yes comment="Corp Access (VLAN 10)"
/interface/bridge/port/add bridge=br-sw interface=ether4 pvid=20 frame-types=admit-only-untagged-and-priority-tagged ingress-filtering=yes comment="Guest Access (VLAN 20)"
/interface/bridge/port/add bridge=br-sw interface=ether5 pvid=30 frame-types=admit-only-untagged-and-priority-tagged ingress-filtering=yes comment="IoT Access (VLAN 30)"
/interface/bridge/port/add bridge=br-sw interface=ether6 pvid=99 frame-types=admit-all ingress-filtering=yes comment="AP Hybrid (PVID 99 + Tagged 10,20,30)"

# Explicit Bridge VLAN egress table
/interface/bridge/vlan/add bridge=br-sw vlan-ids=10 tagged=ether2,ether6 untagged=ether3 comment="VLAN 10 Corporate"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=20 tagged=ether2,ether6 untagged=ether4 comment="VLAN 20 Guest"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=30 tagged=ether2,ether6 untagged=ether5 comment="VLAN 30 IoT"
/interface/bridge/vlan/add bridge=br-sw vlan-ids=99 tagged=br-sw,ether2 untagged=ether6 comment="VLAN 99 Management"

# Management SVI on VLAN 99
/interface/vlan/add name=vlan99-mgmt interface=br-sw vlan-id=99
/ip/address/add address=10.99.99.2/24 interface=vlan99-mgmt comment="Switch Mgmt SVI"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.99.99.1 comment="Mgmt Default Route"
```

### Copy-Pasteable Campus Gateway — SVIs, Stateful Firewall & CAPsMAN v7 (`campus_gw.rsc`)
```routeros
# Bridge VLAN table & SVIs (notice br-campus MUST be in tagged= for every routed VLAN!)
/interface/bridge/add name=br-campus vlan-filtering=yes
/interface/bridge/port/add bridge=br-campus interface=ether2 frame-types=admit-only-vlan-tagged ingress-filtering=yes
/interface/bridge/vlan/add bridge=br-campus vlan-ids=10 tagged=br-campus,ether2
/interface/bridge/vlan/add bridge=br-campus vlan-ids=20 tagged=br-campus,ether2
/interface/bridge/vlan/add bridge=br-campus vlan-ids=30 tagged=br-campus,ether2
/interface/bridge/vlan/add bridge=br-campus vlan-ids=99 tagged=br-campus,ether2

/interface/vlan/add name=vlan10-corp  interface=br-campus vlan-id=10
/interface/vlan/add name=vlan20-guest interface=br-campus vlan-id=20
/interface/vlan/add name=vlan30-iot   interface=br-campus vlan-id=30
/interface/vlan/add name=vlan99-mgmt  interface=br-campus vlan-id=99

/ip/address/add address=10.10.10.1/24 interface=vlan10-corp
/ip/address/add address=10.20.20.1/24 interface=vlan20-guest
/ip/address/add address=10.30.30.1/24 interface=vlan30-iot
/ip/address/add address=10.99.99.1/24 interface=vlan99-mgmt

# Stateful L3 Firewall: INPUT & FORWARD Chains
/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept
/ip/firewall/filter/add chain=input connection-state=invalid action=drop
/ip/firewall/filter/add chain=input in-interface-list=MGMT action=accept comment="Allow VLAN 99 Mgmt & CAPsMAN"
/ip/firewall/filter/add chain=input in-interface-list=ALL-VLANS protocol=udp dst-port=53,67 action=accept comment="Allow VLAN DNS & DHCP"
/ip/firewall/filter/add chain=input in-interface-list=UNTRUSTED action=drop comment="Drop Guest/IoT -> Router Mgmt"
/ip/firewall/filter/add chain=input action=drop comment="Default Drop Input"

/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=CORP action=drop comment="Block Guest/IoT -> Corp"
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=MGMT action=drop comment="Block Guest/IoT -> Mgmt"
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=UNTRUSTED action=drop comment="Isolate Guest <-> IoT"
/ip/firewall/filter/add chain=forward in-interface-list=CORP out-interface-list=WAN action=accept
/ip/firewall/filter/add chain=forward in-interface-list=UNTRUSTED out-interface-list=WAN action=accept
/ip/firewall/filter/add chain=forward in-interface-list=MGMT action=accept
/ip/firewall/filter/add chain=forward action=drop comment="Default Drop Inter-VLAN"

# Native RouterOS v7 CAPsMAN (wifi-qcom modular layers)
/interface/wifi/security/add name=sec-corp  authentication-types=wpa2-psk,wpa3-psk passphrase="CorpCampusKey2026!" ft=yes ft-over-ds=yes
/interface/wifi/security/add name=sec-guest authentication-types=wpa2-psk,wpa3-psk passphrase="GuestWiFiKey2026!"
/interface/wifi/security/add name=sec-iot   authentication-types=wpa2-psk          passphrase="IoTSensorKey2026!"
/interface/wifi/datapath/add name=dp-corp  bridge=br-campus vlan-id=10
/interface/wifi/datapath/add name=dp-guest bridge=br-campus vlan-id=20 client-isolation=yes
/interface/wifi/datapath/add name=dp-iot   bridge=br-campus vlan-id=30 client-isolation=yes
/interface/wifi/capsman/set enabled=yes interfaces=vlan99-mgmt ca-certificate=auto certificate=auto upgrade-policy=suggest-same-version
```

### Line-by-Line: Why These VLAN & CAPsMAN Settings Are Critical
| Setting | Why It Works This Way |
|---|---|
| `tagged=br-campus,ether2` | The bridge CPU interface (`br-campus`) MUST be listed as a `tagged` member on any VLAN where you attach an `/interface/vlan` SVI — otherwise frames arrive on `ether2` but never reach the router's L3 CPU! |
| `frame-types=admit-only-untagged-and-priority-tagged ingress-filtering=yes` | Blocks VLAN hopping attacks on access ports by rejecting pre-tagged 802.1Q frames sent by a malicious endpoint. |
| `connection-state=established,related,untracked` first | Fast-tracks return packets for permitted flows before evaluating drop rules, so `MGMT -> IoT` works while `IoT -> MGMT` is blocked. |
| `interfaces=vlan99-mgmt` on CAPsMAN | Locks AP control-plane registration strictly to the Management VLAN so rogue devices on Guest/IoT cannot contact CAPsMAN. |
| `client-isolation=yes` on `dp-guest` / `dp-iot` | Stops wireless clients on the same SSID from probing or attacking each other over Wi-Fi. |

---

## Stage 5 — IPv4 Services, ARP Hardening, DHCP Relay, Split-Horizon DNS, Hairpin NAT & CGNAT

### Copy-Pasteable Office Gateway Config (`office_gw.rsc`)
```routeros
# L21: Hardened ARP (reply-only) + Static ARP for static-IP server
/interface/bridge/add name=bridge-lan arp=reply-only comment="office-lan-hardened"
/ip/arp/add address=10.50.10.50 mac-address=52:54:00:25:04:02 interface=bridge-lan comment="app-server-static"

# L22: DHCP Server with add-arp=yes + Static Lease + DHCP Relay for branch stub
/ip/pool/add name=pool-office ranges=10.50.10.100-10.50.10.199
/ip/dhcp-server/add name=dhcp-office interface=bridge-lan address-pool=pool-office add-arp=yes disabled=no
/ip/dhcp-server/network/add address=10.50.10.0/24 gateway=10.50.10.1 dns-server=10.50.10.1
/ip/dhcp-server/lease/add address=10.50.10.10 mac-address=52:54:00:25:03:02 server=dhcp-office comment="office-lan-static"
/ip/dhcp-relay/add name=relay-branch interface=bridge-branch dhcp-server=10.50.10.50 local-address=10.50.30.1 disabled=no

# L23: RouterOS DNS Server + Split-Horizon internal override
/ip/dns/set servers=203.0.113.1 allow-remote-requests=yes
/ip/dns/static/add name=portal.ecacorp.lab address=10.50.10.50 comment="split-horizon-internal-portal"

# L24: Deterministic Source NAT + Destination NAT + Hairpin NAT
/ip/firewall/nat/add chain=srcnat out-interface=ether2 action=src-nat to-addresses=203.0.113.2 comment="wan-deterministic-srcnat"
/ip/firewall/nat/add chain=dstnat dst-address=203.0.113.2 protocol=tcp dst-port=8080 action=dst-nat to-addresses=10.50.10.50 to-ports=80 comment="pub-8080-to-app"
/ip/firewall/nat/add chain=srcnat src-address=10.50.10.0/24 dst-address=10.50.10.0/24 out-interface=bridge-lan action=masquerade comment="hairpin-nat-lan"
```

### Copy-Pasteable ISP Edge RFC 6598 CGNAT Port-Block Config (`isp_edge.rsc`)
```routeros
# Deterministic RFC 6598 CGNAT port-block NAT for subscriber 100.64.25.2 (2,000 ports: 20000-21999)
/ip/firewall/nat/add chain=srcnat src-address=100.64.25.2 protocol=tcp action=src-nat to-addresses=198.51.100.25 to-ports=20000-21999 comment="cgnat-sub25-tcp"
/ip/firewall/nat/add chain=srcnat src-address=100.64.25.2 protocol=udp action=src-nat to-addresses=198.51.100.25 to-ports=20000-21999 comment="cgnat-sub25-udp"
/ip/firewall/nat/add chain=srcnat src-address=100.64.25.2 action=src-nat to-addresses=198.51.100.25 comment="cgnat-sub25-icmp"
```

### Line-by-Line: How Each IPv4/NAT Pattern Actually Works
| Rule / Option | Why It Works This Way |
|---|---|
| `arp=reply-only` + `add-arp=yes` | The router stops learning dynamic ARP entries from unknown hosts; only DHCP-leased clients (automatically added to ARP by `add-arp=yes`) and explicit static ARP entries can pass L3 traffic — stopping unauthorized static-IP squatters cold. |
| Split-Horizon DNS (`portal.ecacorp.lab`) | External DNS resolves `portal.ecacorp.lab` to public `203.0.113.2`, while the internal office router overrides it to `10.50.10.50` so LAN users reach the server directly without trombone latency. |
| `action=src-nat to-addresses=203.0.113.2` | Preferred over `masquerade` on static public WAN links: avoids connection-table flush overhead on interface flaps and gives deterministic outbound IP mapping. |
| Hairpin NAT (`src=10.50.10.0/24 dst=10.50.10.0/24 out-interface=bridge-lan`) | Rewrites the LAN client's source IP to the router's LAN IP when accessing the public WAN IP from inside the LAN, forcing the app server's reply back through the router instead of directly to the client (which would otherwise drop the asymmetric TCP SYN-ACK). |
| CGNAT `to-ports=20000-21999` | Allocates a deterministic 2,000-port block on shared public IP `198.51.100.25` for RFC 6598 subscriber `100.64.25.2`, giving instant abuse/law-enforcement attribution without logging every single NAT session. |
