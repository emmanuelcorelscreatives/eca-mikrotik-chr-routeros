# MikroTik CHR & RouterOS v7: Copy-Paste Commands & Explanations Guide (Lessons 1–31)

**Course:** MikroTik CHR & RouterOS: From Basics to Advanced Networking  
**Instructor:** Emmanuel Corels — **Emmanuel Corels Academy** (www.emmanuelcorels.com)  
**RouterOS Version Verified:** 7.25.3 (CHR & RouterBOARD/CRS/CCR equivalents noted)

> Every command below is verified against live labs from Lessons 1–31. Use this guide as your copy-paste reference alongside the video lessons, paying close attention to the **Why & How It Works** notes so you understand every flag before running it in production.

---

## Stage 1 — Networking Fundamentals & MikroTik Ecosystem (Lessons 1–5)

### Lesson 1 — How Networks Work: OSI, TCP/IP, Frames & Packets Explained Live
```bash
nc -zv -w 1 127.0.0.1 9999
printf 'hello' | nc -u -w 1 127.0.0.1 9999
curl -sS -i http://127.0.0.1:8080/
ping -c 2 -W 1 172.30.0.1
```
- **Why & How It Works:** `nc -zv` tests Layer 4 TCP handshakes (SYN → RST when closed), `nc -u` sends connectionless UDP datagrams, `curl -i` reveals Layer 7 HTTP headers riding inside TCP, and `ping` verifies Layer 3 ICMP reachability and RTT.

### Lesson 2 — IPv4 Addressing, Subnetting, CIDR & VLSM Made Practical
```bash
sudo ip netns exec host_a ip -br addr show veth_a
sudo ip netns exec host_b ip route get 10.10.1.50
sudo ip netns exec host_b ip addr flush dev veth_b
sudo ip netns exec host_b ip addr add 10.10.1.150/24 dev veth_b
sudo ip netns exec host_a ping -c 2 -W 1 10.10.1.150
```
- **Why & How It Works:** Mismatched subnet masks (e.g., `/25` vs `/24`) cause one host to treat a peer as off-subnet and send packets to a default gateway instead of ARPing directly. Flushing and setting matching `/24` masks aligns the network/broadcast boundaries immediately.

### Lesson 3 — MAC Addresses, ARP, Switching vs Routing & Default Gateways
```bash
ip neigh show
ip route show
arping -c 2 -I eth0 10.10.1.1
```
- **Why & How It Works:** Within a broadcast domain, hosts resolve next-hop IPv4 addresses to Layer 2 MAC addresses via ARP (`ip neigh`). Across subnets, the Layer 3 IP header stays end-to-end while the Layer 2 Ethernet header is rewritten hop-by-hop at every router.

### Lesson 4 — TCP, UDP, Ports, ICMP & Packet Inspection with Wireshark
```bash
curl -v --connect-timeout 2 http://127.0.0.1:8080
tshark -r captures/01_closed_8080.pcap
ss -tulnp | grep -E '8080|9998'
ping -c 2 127.0.0.1
```
- **Why & How It Works:** `ss -tulnp` lists every listening TCP/UDP socket and owning PID; `tshark` dissects captured frames so you can confirm the 3-way TCP handshake (`SYN`, `SYN-ACK`, `ACK`) versus immediate `RST, ACK` on closed ports.

### Lesson 5 — Stage 1 Finale: MikroTik Hardware (RB/CRS/CCR) vs CHR & Licensing Levels
```routeros
/system/resource/print
/system/license/print
/interface/ethernet/switch/print
```
- **Why & How It Works:** Use `/system/resource/print` to verify CPU architecture (ARM64/TILE/x86_64) and RAM, `/system/license/print` to check CHR tier (Free 1 Mbps, P1, P10, P-Unlimited) or RouterBOARD Level (L4/L5/L6), and `/interface/ethernet/switch/print` to confirm hardware switch-chip capabilities on CRS/RB devices.

---

## Stage 2 — Deploying CHR, Hardware First-Boot & RouterOS v7 Admin (Lessons 6–10)

### Lesson 6 — Deploying MikroTik CHR v7 on KVM/QEMU, VirtualBox & Cloud Platforms
```routeros
/system/identity/set name=chr-lab-01
/system/resource/print
/interface/print
/ip/address/print
/system/license/print
```
- **Why & How It Works:** Always name each router immediately with `/system/identity/set` so multi-node SSH tabs are unmistakable, then verify VirtIO NIC detection (`/interface/print`) and initial DHCP/static management IP (`/ip/address/print`).

### Lesson 7 — First-Boot Access: WinBox, WebFig, SSH, Serial Console & MAC-Telnet
```routeros
/ip/service/print
/ip/service/disable telnet,ftp,www,api
/ip/service/set ssh,winbox address=10.0.0.0/8
/tool/mac-server/set allowed-interface-list=LAN
/tool/mac-server/mac-winbox/set allowed-interface-list=LAN
```
- **Why & How It Works:** Disable cleartext management protocols (`telnet`, `ftp`, `www`), restrict `ssh` and `winbox` to trusted management subnets via `address=`, and lock Layer 2 MAC-Telnet / MAC-WinBox to `LAN` only so WAN attackers cannot probe Layer 2 management.

### Lesson 8 — Safe Mode, QuickSet Pitfalls & RouterOS v7 CLI Navigation Mastery
```routeros
# Press Ctrl+X in CLI to toggle <SAFE> mode before risky firewall/routing edits
/ip/firewall/connection/tracking/set enabled=yes
/ip/firewall/filter/add chain=input action=drop connection-state=new comment="oops-lockout"
/ip/firewall/filter/print
/ip/firewall/filter/remove [find comment="oops-lockout"]
```
- **Why & How It Works:** Safe Mode (`Ctrl+X`) automatically rolls back uncommitted changes if your management session disconnects (e.g., an accidental `chain=input action=drop` rule). Press `Ctrl+X` again once verified to commit. Never run QuickSet on a customized router—it overwrites manual configs.

### Lesson 9 — RouterOS Packages, Upgrades, RouterBOOT Firmware & Netinstall Recovery
```routeros
/system/package/print
/system/package/update/check-for-updates
/system/package/update/install
/system/routerboard/print
/system/routerboard/upgrade
/system/reboot
```
- **Why & How It Works:** RouterOS software (`/system/package`) and physical hardware RouterBOOT firmware (`/system/routerboard`) upgrade in two distinct steps. Always match firmware to the running RouterOS version after an upgrade, and keep Netinstall on hand for corrupted flash recovery.

### Lesson 10 — Stage 2 Finale: Backups, RSC Exports, RBAC, NTP, Logging & Cloud DDNS
```routeros
/system/backup/save name=edge01-before encryption=aes-sha256 password="StrongLabPass!2027"
/export file=edge01-config show-sensitive
/user/add name=netadmin group=full password="StrongAdminPass!2027"
/user/disable admin
/system/ntp/client/set enabled=yes servers=pool.ntp.org
/ip/cloud/set ddns-enabled=yes
/system/logging/action/set remote remote=10.0.2.2 remote-port=514
```
- **Why & How It Works:** Binary `.backup` files are hardware-specific and encrypted (always set `aes-sha256`), while `.rsc` text exports are portable and Git-diffable. Replace the default `admin` account with a named RBAC user, sync clocks via NTP for accurate TLS/logs, and ship logs off-box via remote syslog.

---

## Stage 3 — Layer 2 Switching, Bridges, Bonding & Loop Prevention (Lessons 11–15)

### Lesson 11 — RouterOS Bridges, MAC Tables, Switch Chips & L2/L3 Hardware Offload
```routeros
/interface/bridge/add name=bridge-lan
/interface/bridge/port/add bridge=bridge-lan interface=ether2 hw=yes
/interface/bridge/port/add bridge=bridge-lan interface=ether3 hw=yes
/interface/bridge/host/print detail
```
- **Why & How It Works:** A single hardware-offloaded bridge (`hw=yes`) forwards L2 frames at wire speed in the switch chip instead of punting to the CPU. `/interface/bridge/host/print detail` shows learned MAC addresses, ports, and dynamic vs local flags.

### Lesson 12 — Preventing Layer 2 Loops with RSTP & MSTP on MikroTik
```routeros
/interface/bridge/set bridge-ring protocol-mode=rstp priority=0x1000
/interface/bridge/monitor bridge-ring once
/interface/bridge/port/monitor [find bridge=bridge-ring] once
```
- **Why & How It Works:** Leaving `protocol-mode=none` on a physical ring triggers an instant broadcast storm. Enabling RSTP and explicitly setting the core switch to a lower bridge priority (`0x1000` vs default `0x8000`) guarantees a deterministic root bridge and puts redundant links into `alternate-port` (discarding) until failover.

### Lesson 13 — Link Aggregation: Interface Bonding, 802.3ad LACP & CRS Switch MLAG
```routeros
/interface/bonding/add name=bond-core slaves=ether2,ether3 mode=802.3ad lacp-rate=1sec transmit-hash-policy=layer-2-and-3
/interface/bridge/port/add bridge=bridge-core interface=bond-core
/interface/bonding/monitor bond-core once
```
- **Why & How It Works:** `mode=802.3ad` negotiates LACP dynamically so miswired links fail safely instead of blackholing traffic. `transmit-hash-policy=layer-2-and-3` spreads flows across member links using MAC+IP hashes while preserving per-flow packet order.

### Lesson 14 — Layer 2 Security: Port Isolation, Storm Control, DHCP & IGMP Snooping
```routeros
/interface/bridge/set br-access dhcp-snooping=yes igmp-snooping=yes
/interface/bridge/port/set [find interface=ether2] trusted=yes
/interface/bridge/port/set [find interface=ether3] edge=yes bpdu-guard=yes horizon=1
```
- **Why & How It Works:** `dhcp-snooping=yes` blocks rogue DHCP servers on every untrusted access port (only uplinks get `trusted=yes`). `bpdu-guard=yes` disables access ports that inject rogue BPDUs, and split-horizon (`horizon=1`) prevents peer-to-peer lateral movement between access ports.

### Lesson 15 — Stage 3 Finale: Resilient Multi-Switch Campus Core Architecture
```routeros
/interface/bridge/monitor br-campus once without-paging
/interface/bonding/monitor bond-core once without-paging
/interface/bridge/port/print detail where bridge=br-campus
```
- **Why & How It Works:** Combines deterministic RSTP root hierarchy (`core-1` `0x1000`, `core-2` `0x2000`, `acc-1` `0x8000`), 802.3ad LACP inter-core trunks, DHCP/IGMP Snooping, BPDU Guard, and split-horizon isolation into one verified campus core.

---

## Stage 4 — 802.1Q VLANs, Inter-VLAN Routing & Wireless (CAPsMAN) (Lessons 16–20)

### Lesson 16 — 802.1Q VLAN Fundamentals: Tagged, Untagged & PVID Frames
```routeros
/interface/vlan/add name=vlan10-staff vlan-id=10 interface=ether2
/ip/address/add address=10.10.10.1/24 interface=vlan10-staff
/tool/sniffer/set filter-interface=ether2 file-name=mismatch.pcap
/tool/sniffer/start
```
- **Why & How It Works:** A tagged 802.1Q subinterface (`vlan-id=10`) inserts a 4-byte VLAN tag; if the peer sends untagged frames, Layer 2 silently drops them. Packet sniffing proves tag presence or mismatch in seconds.

### Lesson 17 — Bridge VLAN Filtering: Access, Trunk, Hybrid & 802.1ad QinQ Ports
```routeros
# Lockout-safe order: define ports, VLAN table, and management SVI BEFORE enabling vlan-filtering=yes
/interface/bridge/add name=br0 vlan-filtering=no
/interface/bridge/port/add bridge=br0 interface=ether2 frame-types=admit-only-vlan-tagged
/interface/bridge/port/add bridge=br0 interface=ether3 pvid=10 frame-types=admit-only-untagged-and-priority-tagged
/interface/bridge/vlan/add bridge=br0 vlan-ids=10 tagged=br0,ether2 untagged=ether3
/interface/bridge/vlan/add bridge=br0 vlan-ids=99 tagged=br0,ether2
/interface/vlan/add name=vlan99-mgmt interface=br0 vlan-id=99
/ip/address/add address=10.99.0.1/24 interface=vlan99-mgmt
/interface/bridge/set br0 vlan-filtering=yes
```
- **Why & How It Works:** Adding `br0` itself as a `tagged` member in `/interface/bridge/vlan` is mandatory whenever the router's CPU (SVI) needs to route or be managed on that VLAN. Turning on `vlan-filtering=yes` last prevents administrative lockout.

### Lesson 18 — Inter-VLAN Routing: Router-on-a-Stick vs L3 Hardware Offloading
```routeros
/interface/vlan/add name=vlan10-corp interface=br0 vlan-id=10
/interface/vlan/add name=vlan20-iot  interface=br0 vlan-id=20
/ip/address/add address=10.10.10.1/24 interface=vlan10-corp
/ip/address/add address=10.20.20.1/24 interface=vlan20-iot
# On CRS3xx/CRS5xx switch chips supporting L3HW:
# /interface/ethernet/switch/set 0 l3-hw-offloading=yes
```
- **Why & How It Works:** Each VLAN SVI gets a gateway IP; RouterOS automatically creates connected routes enabling inter-VLAN routing. On supported CRS3xx/CRS5xx hardware, `l3-hw-offloading=yes` moves inter-VLAN routing from CPU to ASIC wire speed.

### Lesson 19 — RouterOS v7 Wi-Fi (wifi-qcom) & CAPsMAN Multi-SSID VLAN Design
```routeros
/interface/wifi/datapath/add name=dp-corp bridge=bridge-campus vlan-id=10
/interface/wifi/security/add name=sec-corp authentication-types=wpa2-psk,wpa3-psk passphrase="CorpWifiPass!2027"
/interface/wifi/configuration/add name=cfg-corp ssid="ECA-Corp" datapath=dp-corp security=sec-corp
/interface/wifi/capsman/set enabled=yes interfaces=vlan99-mgmt ca-certificate=auto certificate=auto
/interface/wifi/provisioning/add action=create-dynamic-enabled master-configuration=cfg-corp
```
- **Why & How It Works:** RouterOS v7 `wifi-qcom` separates configuration into modular profiles (`datapath`, `security`, `channel`, `configuration`, `provisioning`). Binding CAPsMAN strictly to `vlan99-mgmt` with auto TLS certificates keeps AP control traffic off user VLANs.

### Lesson 20 — Stage 4 Finale: Segmented Corporate, Guest & IoT Campus Network
```routeros
/interface/list/add name=MGMT
/interface/list/member/add list=MGMT interface=vlan99-mgmt
/ip/firewall/filter/add chain=forward in-interface=vlan30-iot out-interface=vlan10-corp action=drop comment="Block-IoT-to-Corp"
/ip/firewall/filter/add chain=forward in-interface=vlan20-guest out-interface-list=!WAN action=drop comment="Guest-Internet-Only"
```
- **Why & How It Works:** Combines 802.1Q bridge VLAN filtering, per-VLAN DHCP, CAPsMAN multi-SSID mapping, and stateful Layer 3 isolation so Guest and IoT segments can never reach Corporate or Management networks.

---

## Stage 5 — IPv4 Services, DHCP, DNS & NAT Engineering (Lessons 21–25)

### Lesson 21 — Multi-Subnet IPv4 Design, Secondary IPs & ARP Hardening
```routeros
/ip/address/add address=10.50.10.1/24 interface=ether2 comment="office-primary"
/ip/address/add address=10.50.11.1/24 interface=ether2 comment="office-secondary"
/interface/ethernet/set ether2 arp=reply-only
/ip/arp/print
```
- **Why & How It Works:** Setting `arp=reply-only` stops the router from dynamically learning unauthorized static IPs; only hosts with static ARP entries or DHCP `add-arp=yes` leases can communicate through the gateway.

### Lesson 22 — DHCP Server, Pools, Static Leases, Options & DHCP Relay
```routeros
/ip/pool/add name=pool-office ranges=10.55.10.100-10.55.10.200
/ip/dhcp-server/add name=dhcp-office interface=ether2 address-pool=pool-office add-arp=yes lease-time=1h disabled=no
/ip/dhcp-server/network/add address=10.55.10.0/24 gateway=10.55.10.1 dns-server=10.55.10.1
# On remote branch router (DHCP Relay):
/ip/dhcp-relay/add name=relay-branch interface=ether3 dhcp-server=10.55.99.1 local-address=10.55.20.1 disabled=no
```
- **Why & How It Works:** `add-arp=yes` pairs seamlessly with `arp=reply-only` so valid DHCP clients work automatically while rogue static IPs are dropped. DHCP Relay forwards Layer 2 broadcasts as unicast packets across Layer 3 transit links to a central DHCP server.

### Lesson 23 — RouterOS DNS Resolver, Static Records, Split-Horizon & DoH
```routeros
/ip/dns/set servers=1.1.1.1,9.9.9.9 allow-remote-requests=yes cache-size=8192KiB
/ip/dns/static/add name=app.corp.internal address=10.55.10.50 type=A
/ip/dns/cache/print where name~"corp.internal"
# Block WAN DNS amplification (never leave port 53 open on WAN!):
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=udp dst-port=53 action=drop comment="Block-WAN-DNS-Resolver"
```
- **Why & How It Works:** `allow-remote-requests=yes` turns RouterOS into a fast caching + split-horizon internal DNS resolver. Always block UDP/TCP 53 from `WAN` in `chain=input` so your router is never abused as an open DNS amplifier.

### Lesson 24 — Source NAT, Masquerade, Destination NAT, Hairpin NAT & CGNAT (RFC 6598)
```routeros
# Deterministic static WAN src-nat (preferred over masquerade for fixed public IPs):
/ip/firewall/nat/add chain=srcnat src-address=10.55.10.0/24 out-interface-list=WAN action=src-nat to-addresses=203.0.113.2
# Port forward (Destination NAT):
/ip/firewall/nat/add chain=dstnat dst-address=203.0.113.2 protocol=tcp dst-port=80 action=dst-nat to-addresses=10.55.10.50 to-ports=8080
# Hairpin NAT (LAN client accessing internal server via public IP):
/ip/firewall/nat/add chain=srcnat src-address=10.55.10.0/24 dst-address=10.55.10.50 protocol=tcp dst-port=8080 action=masquerade
# RFC 6598 CGNAT deterministic port block:
/ip/firewall/nat/add chain=srcnat src-address=100.64.10.0/24 out-interface-list=WAN protocol=tcp action=src-nat to-addresses=203.0.113.10 to-ports=20000-21999
```
- **Why & How It Works:** `src-nat` with a fixed `to-addresses` avoids masquerade's full conntrack-flush penalty on link flaps. Hairpin NAT rewrites the LAN client's source IP to the router's LAN IP so the server sends replies back through the router instead of asymmetrically straight to the client.

### Lesson 25 — Stage 5 Finale: Complete Small-Office & ISP Edge NAT Router
```routeros
/ip/arp/print where interface=ether3
/ip/dhcp-server/lease/print
/ip/dns/static/print
/ip/firewall/nat/print stats
```
- **Why & How It Works:** Verifies all four Stage 5 pillars running together end-to-end: `arp=reply-only` + DHCP `add-arp=yes`, DHCP Relay, Split-Horizon DNS, and deterministic `src-nat` / `dst-nat` / Hairpin NAT / RFC 6598 CGNAT.

---

## Stage 6 — Stateful Firewall, Threat Defense & Device Hardening (Lesson 26+)

### Lesson 26 — RouterOS Packet Flow & Stateful Connection Tracking Deep Dive
```routeros
# 1. Inspect connection tracking engine, timeouts, and table capacity
/ip/firewall/connection/tracking/print
/ip/firewall/connection/print detail where src-address~"10.60.10.10"

# 2. Prove transit packet path (mangle trace: prerouting -> forward -> postrouting)
/ip/firewall/mangle/add chain=prerouting src-address=10.60.10.10 dst-address=198.51.100.80 action=passthrough comment="TRACE-1-PREROUTING"
/ip/firewall/mangle/add chain=forward src-address=10.60.10.10 dst-address=198.51.100.80 action=passthrough comment="TRACE-2-FORWARD"
/ip/firewall/mangle/add chain=postrouting src-address=10.60.10.10 dst-address=198.51.100.80 action=passthrough comment="TRACE-3-POSTROUTING"
/ip/firewall/mangle/print stats

# 3. Clean 4-Rule Stateful Forward Policy + FastTrack
/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection hw-offload=no comment="0-FastTrack-Established-Related"
/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="1-Accept-Established-Related-Untracked"
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="2-Drop-Invalid"
/ip/firewall/filter/add chain=forward in-interface-list=LAN connection-state=new action=accept comment="3-Allow-LAN-New-Outbound"
/ip/firewall/filter/add chain=forward action=drop comment="4-Default-Drop-All-Other-Forward"
/ip/firewall/filter/print stats

# 4. Raw Table Prerouting notrack (skip conntrack RAM for flood/monitoring traffic)
/ip/firewall/raw/add chain=prerouting protocol=icmp dst-address=198.51.100.80 action=notrack comment="RAW-NOTRACK-ICMP-MONITOR"
/ip/firewall/raw/add chain=prerouting protocol=icmp src-address=198.51.100.80 action=notrack comment="RAW-NOTRACK-ICMP-REPLY"
/ip/firewall/raw/print stats
/ip/firewall/connection/print where protocol="icmp"
```
- **Why & How It Works:**
  - **Packet Flow Order:** `Raw Prerouting` → `Conntrack` → `Mangle Prerouting` → `Dst-NAT` → `Routing Decision` → (`Input` if local IP, `Forward` if transit IP) → `Mangle Postrouting` → `Src-NAT / Masquerade`.
  - **Why `input` misses transit traffic:** A rule in `chain=input` only inspects packets destined for an IP owned by the router itself. Transit LAN→WAN traffic always takes `chain=forward`.
  - **Stateful 4-Rule Policy:** Rule 1 accepts return packets (`established,related`) and `raw`-exempted packets (`untracked`); Rule 2 drops malformed/out-of-state packets (`invalid`); Rule 3 permits new outbound flows only from `LAN`; Rule 4 drops every unsolicited WAN packet by default.
  - **FastTrack (`F` flag):** Accelerates established/related flows by bypassing Simple Queues, Mangle, and most Filter rules—always keep an `accept established,related,untracked` rule right beneath it because `fasttrack-connection` does not stop rule evaluation on the triggering packet, and exclude QoS/Policy-Routing/IPsec flows from FastTrack.
  - **Raw `notrack`:** Runs *before* connection tracking, keeping high-volume monitoring or flood traffic completely out of conntrack RAM (`max-entries`).

### Lesson 27 — Building Production Input & Forward Chains with Address Lists
```routeros
# 1. Interface Lists: name groups of interfaces so rules stay readable
/interface/list/add name=WAN
/interface/list/add name=LAN
/interface/list/add name=MGMT
/interface/list/member/add list=MGMT interface=ether1
/interface/list/member/add list=WAN interface=ether2
/interface/list/member/add list=LAN interface=ether3
/interface/list/member/print

# 2. Address Lists: name groups of IPs once, reference them from many rules
/ip/firewall/address-list/add list=MGMT-ADMINS address=10.60.10.10 comment="Ops Admin Workstation"
/ip/firewall/address-list/add list=LAN-SUBNETS address=10.60.10.0/24 comment="Trusted Internal LAN"
/ip/firewall/address-list/add list=BLOCKED-HOSTS address=198.51.100.99 comment="Blocked External Target"
/ip/firewall/address-list/print

# 3. Production INPUT chain (traffic destined to the router itself)
/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="IN-01: Accept established/related/untracked"
/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="IN-02: Drop invalid packets"
/ip/firewall/filter/add chain=input in-interface-list=MGMT action=accept comment="IN-03: Accept out-of-band MGMT port"
/ip/firewall/filter/add chain=input protocol=icmp action=accept comment="IN-04: Accept ICMP diagnostics"
/ip/firewall/filter/add chain=input in-interface-list=LAN src-address-list=MGMT-ADMINS protocol=tcp dst-port=22,80,8291 action=accept comment="IN-05: Accept SSH/WebFig/WinBox from MGMT-ADMINS"
/ip/firewall/filter/add chain=input in-interface-list=LAN protocol=udp dst-port=53 action=accept comment="IN-06: Accept LAN DNS (UDP/53)"
/ip/firewall/filter/add chain=input action=drop log=yes log-prefix="INPUT-DROP: " comment="IN-07: Default-deny all other input"
/ip/firewall/filter/print stats where chain=input
/log/print where message~"INPUT-DROP"

# 4. Production FORWARD chain (transit traffic passing through the router)
/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection comment="FWD-01: FastTrack established/related"
/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="FWD-02: Accept established/related/untracked"
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="FWD-03: Drop invalid forward packets"
/ip/firewall/filter/add chain=forward in-interface-list=LAN dst-address-list=BLOCKED-HOSTS action=drop log=yes log-prefix="EGRESS-BLOCK: " comment="FWD-04: Block LAN egress to BLOCKED-HOSTS"
/ip/firewall/filter/add chain=forward in-interface-list=LAN out-interface-list=WAN src-address-list=LAN-SUBNETS action=accept comment="FWD-05: Allow trusted LAN-SUBNETS to WAN"
/ip/firewall/filter/add chain=forward in-interface-list=WAN connection-nat-state=dstnat action=accept comment="FWD-06: Allow explicit DST-NAT port forwards"
/ip/firewall/filter/add chain=forward action=drop log=yes log-prefix="FWD-DROP: " comment="FWD-07: Default-deny all other forward traffic"
/ip/firewall/filter/print stats where chain=forward

# 5. Temporary maintenance access: dynamic entry, removed automatically after 5 minutes
/ip/firewall/address-list/add list=MGMT-ADMINS address=10.60.10.50 timeout=5m comment="Temp Maintenance Access"
```
- **Why & How It Works:**
  - **Empty filter = open router:** RouterOS ends every chain with an implicit accept, so before any rule exists wan-host can ping edge-fw, open WebFig (HTTP 200) and reach LAN host `10.60.10.10`.
  - **Lists instead of repeated IPs:** `in-interface-list` and `src-address-list` / `dst-address-list` match named groups. Adding a new admin or blocked host later means one address-list entry, not a rule edit.
  - **INPUT order:** IN-01 lets replies of the router's own sessions through first; IN-02 drops broken state; IN-03 keeps the out-of-band MGMT port reachable so you cannot lock yourself out; IN-04 allows ping; IN-05 allows SSH (22), WebFig (80) and WinBox (8291) only from `MGMT-ADMINS` arriving on LAN; IN-06 allows LAN DNS to the router; IN-07 drops and logs everything else as `INPUT-DROP:`.
  - **Allow before drop:** always add the management allow rules before the final drop rule, and use Safe Mode (Ctrl-X) on remote routers.
  - **FORWARD order:** FWD-01 FastTracks established/related transit flows (on CHR 7.25.3 `hw-offload=yes` is rejected: `bad parameter hw-offload`); FWD-02 accepts established/related/untracked; FWD-03 drops invalid; FWD-04 drops LAN egress to `BLOCKED-HOSTS` and logs `EGRESS-BLOCK:`; FWD-05 allows `LAN-SUBNETS` from LAN to WAN; FWD-06 allows inbound WAN traffic only when it is a DST-NAT port forward; FWD-07 drops and logs the rest as `FWD-DROP:`.
  - **Dynamic timeout:** `timeout=5m` creates a dynamic (`D`) entry that RouterOS deletes itself, so temporary access needs no rule reordering and no manual cleanup.


---

## Stage 6, Lesson 28 — Port Knocking & Dynamic Address Lists

**Goal:** Replace static wide-open WAN SSH with dynamic, RAM-only address lists that automatically ban brute-force scanners in 4 attempts and hide SSH behind a stealth 3-port knocking sequence (`4101 -> 7202 -> 9303`).

### 1. 3-Stage Dynamic SSH Brute-Force Trap (Highest Stage First)
```rsc
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 src-address-list=SSH-BLACKLIST action=drop log=yes log-prefix="SSH-BRUTE-DROP: " comment="Drop-SSH-Blacklist"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-3 action=add-src-to-address-list address-list=SSH-BLACKLIST address-list-timeout=1d comment="SSH-Stage3-to-Blacklist"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-2 action=add-src-to-address-list address-list=SSH-STAGE-3 address-list-timeout=1m comment="SSH-Stage2-to-Stage3"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new src-address-list=SSH-STAGE-1 action=add-src-to-address-list address-list=SSH-STAGE-2 address-list-timeout=1m comment="SSH-Stage1-to-Stage2"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 connection-state=new action=add-src-to-address-list address-list=SSH-STAGE-1 address-list-timeout=1m comment="SSH-First-Attempt-Stage1"
```

### 2. Stealth 3-Port Knocking Sequence (`4101 -> 7202 -> 9303`)
```rsc
/ip/firewall/filter/add chain=input in-interface=ether2 src-address-list=SSH-BLACKLIST action=drop log=yes log-prefix="SSH-BRUTE-DROP: " comment="Drop-SSH-Blacklist"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=4101 action=add-src-to-address-list address-list=KNOCK-STAGE-1 address-list-timeout=15s comment="Port-Knock-Stage-1"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=7202 src-address-list=KNOCK-STAGE-1 action=add-src-to-address-list address-list=KNOCK-STAGE-2 address-list-timeout=15s comment="Port-Knock-Stage-2"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=9303 src-address-list=KNOCK-STAGE-2 action=add-src-to-address-list address-list=KNOCK-UNLOCKED address-list-timeout=15m log=yes log-prefix="KNOCK-UNLOCK: " comment="Port-Knock-Unlock-SSH"
/ip/firewall/filter/add chain=input in-interface=ether2 protocol=tcp dst-port=22 src-address-list=KNOCK-UNLOCKED action=accept comment="Allow-Knocked-SSH"
/ip/firewall/filter/add chain=input in-interface=ether2 action=drop log=yes log-prefix="WAN-INPUT-DROP: " comment="Drop-All-Other-WAN"
```

### 3. Live Verification & Audit Commands
```rsc
/ip/firewall/address-list/print
/ip/firewall/filter/print stats
/log/print where topics~"firewall" and message~"SSH-BRUTE-DROP|KNOCK-UNLOCK|WAN-INPUT-DROP"
```

### How & Why It Works (Line-by-Line)
- **Highest stage first:** `add-src-to-address-list` in `/ip/firewall/filter` automatically continues rule evaluation (RouterOS v7 does not take a `passthrough` parameter here). Placing Stage 3 above Stage 2 above Stage 1 guarantees one new TCP SYN promotes at most one stage per attempt; reversing the order causes a single packet to cascade straight into `SSH-BLACKLIST`.
- **Dynamic (`D`) RAM-only entries:** `address-list-timeout` creates volatile RAM entries (`D` flag) with zero flash wear; expired timers auto-clean without rule edits and reset cleanly on reboot.
- **Zero accept rules on knock ports:** Knock packets to TCP `4101`, `7202`, and `9303` match `add-src-to-address-list` and then fall through to `Drop-All-Other-WAN`, so external scanners receive zero TCP SYN-ACK or RST replies.
- **Blacklist above knocking:** Dropping `SSH-BLACKLIST` across all WAN ports before Stage 1 prevents already-banned scanners from even attempting to knock.
- **Production reality check:** Treat port knocking as defense-in-depth or an emergency fallback — use an encrypted VPN (WireGuard or TREJJ VPN) for routine remote management, keep unlock timeouts short (especially behind shared office NAT or carrier-grade NAT), and always pair with strong SSH key authentication.

---

## Stage 6, Lesson 29 — RouterOS Raw Table, Bogon Filtering & DDoS / SYN-Flood Defense

**Goal:** Drop spoofed bogons, malformed TCP scans, ICMP bursts, and repeat DDoS attackers in `/ip/firewall/raw` **before** connection tracking allocates RAM, while layering kernel TCP SYN cookies, a `SYN-FLOOD` jump chain, `connection-limit`, and TCP `tarpit`.

### 1. 11-Prefix WAN `BOGONS` Address List
```rsc
/ip/firewall/address-list/add list=BOGONS address=0.0.0.0/8 comment="RFC1122-This-Network"
/ip/firewall/address-list/add list=BOGONS address=10.0.0.0/8 comment="RFC1918-Private-A"
/ip/firewall/address-list/add list=BOGONS address=100.64.0.0/10 comment="RFC6598-CGNAT"
/ip/firewall/address-list/add list=BOGONS address=127.0.0.0/8 comment="RFC1122-Loopback"
/ip/firewall/address-list/add list=BOGONS address=169.254.0.0/16 comment="RFC3927-Link-Local"
/ip/firewall/address-list/add list=BOGONS address=172.16.0.0/12 comment="RFC1918-Private-B"
/ip/firewall/address-list/add list=BOGONS address=192.0.2.0/24 comment="RFC5737-TEST-NET-1"
/ip/firewall/address-list/add list=BOGONS address=192.168.0.0/16 comment="RFC1918-Private-C"
/ip/firewall/address-list/add list=BOGONS address=198.18.0.0/15 comment="RFC2544-Benchmark"
/ip/firewall/address-list/add list=BOGONS address=224.0.0.0/4 comment="RFC5771-Multicast"
/ip/firewall/address-list/add list=BOGONS address=240.0.0.0/4 comment="RFC1112-Reserved"
```

### 2. Pre-Conntrack `/ip/firewall/raw` Prerouting Defense + Symmetric `notrack`
```rsc
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN src-address-list=DDOS-ATTACKERS action=drop comment="RAW-DROP-DDOS-LIST"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN src-address-list=BOGONS action=drop comment="RAW-DROP-WAN-BOGONS"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=fin,syn action=drop comment="RAW-DROP-BAD-TCP-SYN-FIN"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=syn,rst action=drop comment="RAW-DROP-BAD-TCP-SYN-RST"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=!fin,!syn,!rst,!ack action=drop comment="RAW-DROP-TCP-NULL-SCAN"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=icmp dst-limit=5,10,src-address/10s action=accept comment="RAW-ALLOW-SAFE-ICMP"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN protocol=icmp action=drop comment="RAW-DROP-ICMP-FLOOD"
/ip/firewall/raw/add chain=prerouting src-address=10.60.10.10 dst-address=203.0.113.1 protocol=udp dst-port=53 action=notrack comment="RAW-NOTRACK-TRUSTED-DNS-OUT"
/ip/firewall/raw/add chain=prerouting src-address=203.0.113.1 dst-address=10.60.10.10 protocol=udp src-port=53 action=notrack comment="RAW-NOTRACK-TRUSTED-DNS-IN"
```

### 3. Kernel SYN Cookies, `SYN-FLOOD` Chain, `connection-limit`, and `tarpit`
```rsc
/ip/settings/set tcp-syncookies=yes
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp tcp-flags=syn connection-state=new action=jump jump-target=SYN-FLOOD place-before=[find where comment="Public-Web-Service"] comment="Jump-WAN-SYN-To-SYN-FLOOD"
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=80 connection-limit=8,32 action=add-src-to-address-list address-list=DDOS-ATTACKERS address-list-timeout=10m place-before=[find where comment="Public-Web-Service"] comment="Detect-TCP-Conn-Limit"
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=80 src-address-list=DDOS-ATTACKERS action=tarpit place-before=[find where comment="Public-Web-Service"] comment="Tarpit-TCP-Abusers"
/ip/firewall/filter/add chain=SYN-FLOOD protocol=tcp tcp-flags=syn dst-limit=5,10,src-address/10s action=return comment="Allow-Normal-SYN-Rate"
/ip/firewall/filter/add chain=SYN-FLOOD action=add-src-to-address-list address-list=DDOS-ATTACKERS address-list-timeout=10m comment="Flag-SYN-Flood-Source"
/ip/firewall/filter/add chain=SYN-FLOOD protocol=tcp action=tarpit comment="Tarpit-SYN-Flood"
```

### 4. Live Verification & `/tool/torch` Commands
```rsc
/ip/firewall/raw/print stats without-paging
/ip/firewall/filter/print stats without-paging
/ip/firewall/connection/print count-only
/ip/firewall/address-list/print without-paging
/tool/torch interface=ether2 ip-protocol=any src-address=0.0.0.0/0 duration=3
```

### How & Why It Works (Line-by-Line)
- **Why Raw runs before Conntrack:** A drop rule in `/ip/firewall/filter` executes *after* connection tracking has already allocated a RAM state entry and hashed the 5-tuple. Dropping `DDOS-ATTACKERS`, `BOGONS`, malformed TCP flags, and excess ICMP in `/ip/firewall/raw` (`chain=prerouting`) discards attack traffic statelessly before conntrack touches it.
- **`in-interface-list=WAN` is mandatory on bogons:** Applying `BOGONS` without `in-interface-list=WAN` would blackhole your own RFC 1918 LAN subnets (`10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`). If your ISP assigns CGNAT (`100.64.0.0/10`) on WAN, remove `100.64.0.0/10` from `BOGONS`.
- **Symmetric `action=notrack` & `untracked`:** Packets marked `notrack` bypass conntrack and arrive in the filter table with `connection-state=untracked` (so your top filter accept rule must include `established,related,untracked`, and NAT will not run on untracked flows). Always add both outbound and return `notrack` rules.
- **Closed feedback loop (Filter -> Dynamic List -> Raw):** The `SYN-FLOOD` jump chain and `connection-limit=8,32` catch TCP floods and add the abuser to `DDOS-ATTACKERS` (`timeout=10m`). Because rule #0 in `/ip/firewall/raw` drops `DDOS-ATTACKERS`, every subsequent packet from that attacker is killed pre-conntrack.
- **RouterOS v7.25.3 syntax checks:** `action=tarpit` requires `protocol=tcp`; `/tool/torch` uses `ip-protocol=any` (not `protocol=`); and volumetric floods that saturate your ISP uplink still require upstream BGP RTBH / FlowSpec or scrubbing.

---

## Lesson 30 — Device Hardening, SSH Keys, PKI/SSL & RoMON (Stage 6 Finale)

### Complete Hardening & Stage 6 Finale Commands (RouterOS 7.25.3)
```routeros
# 1. Disable plaintext services & restrict available-from
/ip/service/set telnet,ftp,www,api disabled=yes
/ip/service/set ssh,winbox address=10.30.0.0/24,10.0.2.0/24
/ip/service/print

# 2. Layer 2 lockdown (Neighbor Discovery & MAC servers)
/ip/neighbor/discovery-settings/set discover-interface-list=MGMT
/tool/mac-server/set allowed-interface-list=MGMT
/tool/mac-server/mac-winbox/set allowed-interface-list=MGMT
/tool/mac-server/ping/set enabled=no

# 3. Least-privilege group, named accounts, ed25519 SSH & strong-crypto
/user/group/add name=netops-ro policy=read,ssh,winbox,web,romon,!write,!sensitive,!password comment="Read-only audit group"
/user/add name=corels-ops group=full password="<STRONG_PW>" address=10.30.0.0/24,10.0.2.0/24 comment="Primary SSH-key operator"
/user/add name=auditor-ro group=netops-ro password="<STRONG_PW>" address=10.30.0.0/24,10.0.2.0/24 comment="Read-only auditor"
/user/ssh-keys/import public-key-file=corels_ops_ed25519.pub user=corels-ops
/ip/ssh/set strong-crypto=yes host-key-type=ed25519 password-authentication=yes-if-no-key
/user/disable admin

# 4. Local EC secp384r1 PKI, TLS 1.2 (www-ssl & api-ssl) & CA verification
/certificate/add name=eca-root-ca common-name="ECA-Lab-Root-CA" key-size=secp384r1 days-valid=3650 key-usage=crl-sign,key-cert-sign
/certificate/sign eca-root-ca ca-crl-host=10.30.0.1 name=eca-root-ca
/certificate/add name=edge-fw-tls common-name=edge-fw.ecacademy.lab subject-alt-name=DNS:edge-fw.ecacademy.lab,IP:10.30.0.1,IP:127.0.0.1 key-size=secp384r1 days-valid=825 key-usage=digital-signature,key-encipherment,tls-server
/certificate/sign edge-fw-tls ca=eca-root-ca name=edge-fw-tls
/ip/service/set www-ssl certificate=edge-fw-tls tls-version=only-1.2 address=10.30.0.0/24,10.0.2.0/24 disabled=no
/ip/service/set api-ssl certificate=edge-fw-tls tls-version=only-1.2 address=10.30.0.0/24,10.0.2.0/24 disabled=no
/certificate/export-certificate eca-root-ca type=pem file-name=eca-root-ca
# Verify without -k: curl -sS -I --cacert eca-root-ca.crt https://127.0.0.1:8342/
# Public FQDN + TCP 80 open: /certificate/enable-ssl-certificate dns-name=fw.yourdomain.com

# 5. RoMON out-of-band overlay (forbid WAN, allow MGMT)
/tool/romon/set enabled=yes secrets="<SHARED_SECRET>"
/tool/romon/port/add interface=ether2 forbid=yes comment="Never allow RoMON on WAN"
/tool/romon/port/add interface=ether3 forbid=no comment="Allow RoMON on MGMT"
/tool/romon/discover duration=3
/tool/romon/ping 52:54:00:30:02:03 count=3

# 6. Stage 6 Finale Unified Firewall (L26-L30 Combined)
/ip/firewall/address-list/add list=BOGONS address=10.0.0.0/8 comment="RFC1918"
/ip/firewall/address-list/add list=BOGONS address=100.64.0.0/10 comment="CGNAT"
/ip/firewall/address-list/add list=BOGONS address=192.0.2.0/24 comment="TEST-NET-1"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN src-address-list=BOGONS action=drop comment="L29: Drop spoofed bogons before conntrack"
/ip/firewall/address-list/add list=TRUSTED_MGMT address=10.30.0.0/24 comment="MGMT-LAN"
/ip/firewall/address-list/add list=TRUSTED_MGMT address=10.0.2.0/24 comment="Lab-Host-MGMT"
/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept
/ip/firewall/filter/add chain=input connection-state=invalid action=drop
/ip/firewall/filter/add chain=input src-address-list=TRUSTED_MGMT action=accept
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=4111 action=add-src-to-address-list address-list=KNOCK_S1 address-list-timeout=15s
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=5222 src-address-list=KNOCK_S1 action=add-src-to-address-list address-list=KNOCK_S2 address-list-timeout=15s
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=6333 src-address-list=KNOCK_S2 action=add-src-to-address-list address-list=WAN_KNOCK_ALLOW address-list-timeout=15m
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=22 src-address-list=WAN_KNOCK_ALLOW action=accept
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=22 action=add-src-to-address-list address-list=SSH_BLACKLIST address-list-timeout=1h
/ip/firewall/filter/add chain=input in-interface-list=WAN action=drop
/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop
/ip/firewall/filter/add chain=forward in-interface-list=MGMT out-interface-list=WAN action=accept
/ip/firewall/filter/add chain=forward action=drop
```

### How & Why It Works (Line-by-Line)
- **Defense-in-depth management plane:** Disabling `telnet, ftp, www, api` kills plaintext credential leaks, while `available-from` restricts `ssh, winbox, www-ssl, api-ssl` at the service daemon itself—even if a firewall rule is temporarily misconfigured.
- **Layer 2 isolation:** Locking Neighbor Discovery, MAC-Server, and MAC-WinBox to `MGMT` stops MNDP/CDP/LLDP identity broadcasts and Layer 2 management attempts on WAN interfaces.
- **`password-authentication=yes-if-no-key` & `strong-crypto=yes`:** Keyed accounts like `corels-ops` can only log in with their `ed25519` private key (password attempts are rejected with `Permission denied`), while modern ciphers/MACs replace legacy SHA-1/weak DH. Always test your new key login before running `/user/disable admin`.
- **EC `secp384r1` PKI with SANs:** Elliptic-curve keys sign in under a second on CHR, and Subject Alternative Names (`DNS:` + `IP:`) satisfy modern TLS clients so `curl --cacert eca-root-ca.crt` validates cleanly without `-k`.
- **RoMON out-of-band rescue:** RoMON operates at Layer 2 with a shared secret so `mgmt-jump` can still reach `edge-fw` even if Layer 3 IP breaks—provided `forbid=yes` is explicitly set on every WAN port.

---

## Lesson 31 — Routing Table Anatomy: Administrative Distance, Scope & ECMP (Stage 7 Opener)

### Routing Table Commands (RouterOS 7.25.3, verified on core-rtr)
```routeros
# 0. Keep the management address but drop the DHCP default route, so missing routes show "no route"
/ip dhcp-client set [find] add-default-route=no

# 1. Read the table: D dynamic, A active, I inactive, c connected, s static, + ECMP
/ip route print
/ip route print detail
/routing route print where afi=ip

# 2. Static route to the remote service (fixes "no route")
/ip route add dst-address=198.51.100.0/24 gateway=10.31.12.2 comment="Primary via gw-a"
/ping 198.51.100.10 count=3
/ip route check 198.51.100.10 once

# 3. Blackhole route: no gateway, silently discards, flag B
/ip route add dst-address=192.0.2.0/24 blackhole comment="Blackhole TEST-NET-1"

# 4. Floating backup with a higher administrative distance
/ip route add dst-address=198.51.100.0/24 gateway=10.31.13.2 distance=2 comment="Backup via gw-b"
/interface disable ether2
/ip route print
/interface enable ether2

# 5. Recursive next hop: target-scope must be higher than the resolving route's scope
/ip route add dst-address=172.16.31.1/32 gateway=10.31.12.2 comment="Loopback reachable via gw-a"
/ip route add dst-address=203.0.113.0/24 gateway=172.16.31.1 comment="Recursive via loopback"
/ip route set [find comment="Recursive via loopback"] target-scope=30

# 6. ECMP: equal distance makes both routes active (A s +)
/ip route set [find comment="Backup via gw-b"] distance=1
/ip firewall filter add chain=output dst-address=198.51.100.10 out-interface=ether2 action=passthrough comment="Count ECMP via gw-a"
/ip firewall filter add chain=output dst-address=198.51.100.10 out-interface=ether3 action=passthrough comment="Count ECMP via gw-b"
/ip firewall filter print stats
```

### Why & How It Works
- **Connected vs static:** connected routes are created automatically with distance 0 and scope 10. Static routes default to distance 1, scope 30 and target-scope 10.
- **Distance (administrative distance):** when routes to the same prefix compete, the lowest distance wins. A backup at distance 2 is listed as `s` without `A` while the primary is usable. The `I` flag means the route cannot be used at all, for example its gateway is unreachable, and its `immediate-gw` is empty.
- **Blackhole:** a blackhole route discards matching traffic locally. `/routing/route/print` shows the `B` flag.
- **Scope and target-scope:** a recursive gateway is resolved through another route. In this lab the recursive route stayed inactive with the default target-scope 10 while the route to its gateway was a static route with scope 30. Setting `target-scope=30` resolved `immediate-gw` to `10.31.12.2%ether2`. With the resolving route at scope 10, target-scope 10 still failed and target-scope 11 succeeded.
- **ECMP:** two active routes to the same prefix with the same distance are marked `+`. RouterOS hashes flows across the gateways. In the capture, the ether2 counter recorded 10 packets and the ether3 counter recorded 8 packets.

---

## Lesson 32 — RouterOS v7 Routing Tables, Rules & Policy-Based Routing

**Topology:** `gw-a` (ISP-A, `10.32.12.2/30`) <-> `core-rtr` (`bridge-corp 10.32.10.1/24`, `bridge-guest 10.32.20.1/24`) <-> `gw-b` (ISP-B, `10.32.13.2/30`). Both gateways host `198.51.100.10/24` (web) and `203.0.113.10/24` (app); `gw-a` also hosts `10.32.50.10/24` (internal Corp Branch, reachable only via `main`).

### 1. Declare Custom FIB Routing Table (`fib` Flag Required in v7)

```routeros
# Naive / Failure-First (RouterOS v6 habit — rejected in v7):
/ip/route/add dst-address=0.0.0.0/0 gateway=10.32.13.2 routing-table=to-isp-b
# -> input does not match any value of routing-table

# Missing fib trap: table accepts routes in RIB, but /routing/rule rejects it:
/routing/table/add name=to-isp-b
/ip/route/add dst-address=0.0.0.0/0 gateway=10.32.13.2 routing-table=to-isp-b comment="Guest-via-ISP-B"

# Hardened / Correct in RouterOS v7 — enable FIB:
/routing/table/set [find where name=to-isp-b] fib
/routing/table/print
```

**How it works:** In RouterOS v7, routing tables must be declared before routes or rules reference them, and `fib` is mandatory so the kernel builds a Forwarding Information Base for packet forwarding.

### 2. Source-Based Policy Routing (`/routing/rule`) & Rule-Order Protection

```routeros
# Steer Guest subnet out ISP-B (strict isolation mode):
/routing/rule/add src-address=10.32.20.0/24 action=lookup-only-in-table table=to-isp-b comment="Guest-to-ISP-B"

# CRITICAL: Keep internal RFC1918 subnets in main at position 0 (prevents inter-VLAN/branch loops):
/routing/rule/add dst-address=10.32.0.0/16 action=lookup table=main place-before=0 comment="Keep-Internal-in-Main"

# Verify rule order:
/routing/rule/print

# Failover vs Isolation:
# action=lookup-only-in-table -> drops Guest traffic if ISP-B goes down (strict isolation)
# action=lookup               -> falls back to main (ISP-A) if ISP-B goes down (automatic failover)
/routing/rule/set [find where comment="Guest-to-ISP-B"] action=lookup
```

**How it works:** Routing rules run top-to-bottom outside connection tracking. Putting `dst-address=10.32.0.0/16 action=lookup table=main` at index 0 guarantees internal corporate traffic never leaks out ISP-B.

### 3. Firewall Mangle PBR (L3/L4 `mark-connection` + `mark-routing`)

```routeros
# Router-originated test traffic (chain=output):
/ip/firewall/mangle/add chain=output dst-address=203.0.113.0/24 connection-mark=no-mark \
  action=mark-connection new-connection-mark=cm-isp-b passthrough=yes comment="Mark-App-Conn-ISP-B"
/ip/firewall/mangle/add chain=output connection-mark=cm-isp-b \
  action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Steer-App-to-ISP-B"

# Forwarded LAN client traffic (chain=prerouting, TCP 80/443):
/ip/firewall/mangle/add chain=prerouting src-address=10.32.10.0/24 dst-address=203.0.113.0/24 \
  protocol=tcp dst-port=80,443 connection-mark=no-mark \
  action=mark-connection new-connection-mark=cm-isp-b passthrough=yes comment="LAN-Web-Conn-ISP-B"
/ip/firewall/mangle/add chain=prerouting in-interface=bridge-corp connection-mark=cm-isp-b \
  action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="LAN-Steer-to-ISP-B"
/ip/firewall/mangle/print stats
```

### 4. FastTrack Safety Guard (Prevent FastTrack from Bypassing PBR)

```routeros
# Unsafe default (FastTrack skips mangle -> breaks mark-routing on established packets):
/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection

# Hardened production rule (FastTrack ONLY unmarked traffic; accept PBR flows below it):
/ip/firewall/filter/set [find where action=fasttrack-connection] connection-mark=no-mark comment="Safe-FastTrack-Skip-PBR-Marks"
/ip/firewall/filter/add chain=forward connection-state=established,related action=accept comment="Accept-Established-Including-PBR"
/ip/firewall/filter/print
```


---

## Lesson 33 — VRF on RouterOS v7: Isolated Routing Tables, Route Leaking & Management VRF

**Stage 7 — Static Routing, VRF, Policy Routing & Multi-WAN Resilience**
**Lab Topology:** 3-node CHR 7.25.3 (`cust-a` 10.33.12.2/30 with `192.168.100.1/24` <-> `pe-rtr` <-> `cust-b` 10.33.13.2/30 with overlapping `192.168.100.1/24` + shared service `10.33.200.1/24`, plus `pe-rtr` `bridge-oob 10.33.250.1/24`).

### 1. Failure-First: Overlapping Subnets Collide in `main`

```routeros
# All interfaces start in VRF=main (zero cross-tenant isolation):
/ip/address/print
# On cust-a, pinging cust-b transit 10.33.13.2 succeeds (cross-tenant leak!)
# Adding both tenants' identical 192.168.100.0/24 in main creates an ECMP collision (As+):
/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.12.2 comment="Tenant-A-in-main"
/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.13.2 comment="Tenant-B-in-main"
/ip/route/print where dst-address=192.168.100.0/24
```

**Why it fails:** In `main`, two equal-distance static routes to `192.168.100.0/24` merge into ECMP (`As+`). RouterOS hashes flows across two completely different tenants.

### 2. Creating Isolated VRFs & `@vrf` Static Routes

```routeros
# Remove conflicting main routes:
/ip/route/remove [find where static]

# Create isolated VRFs (RouterOS v7 automatically creates matching D fib routing tables!):
/ip/vrf/add name=vrf-alpha interfaces=ether2 comment="Tenant-A-VRF"
/ip/vrf/add name=vrf-beta interfaces=ether3 comment="Tenant-B-VRF"
/ip/vrf/print
/routing/table/print
/ip/route/print

# Route identical overlapping 192.168.100.0/24 subnets cleanly with @vrf gateway syntax:
/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.12.2@vrf-alpha routing-table=vrf-alpha comment="Tenant-A-LAN"
/ip/route/add dst-address=192.168.100.0/24 gateway=10.33.13.2@vrf-beta routing-table=vrf-beta comment="Tenant-B-LAN"

# Verify independently from pe-rtr using vrf= parameter:
/ping 192.168.100.1 vrf=vrf-alpha count=3
/ping 192.168.100.1 vrf=vrf-beta count=3
```

**How it works:** Appending `@vrf-alpha` tells RouterOS v7 to resolve the next-hop gateway inside `vrf-alpha` instead of `main`. Connected routes automatically migrate out of `main` into each interface's VRF, sealing cross-tenant traffic (`net unreachable`).

### 3. Controlled Symmetric Cross-VRF Route Leaking

```routeros
# 1. Home route for shared service in vrf-beta:
/ip/route/add dst-address=10.33.200.0/24 gateway=10.33.13.2@vrf-beta routing-table=vrf-beta comment="Shared-Svc-in-Beta"

# 2. Forward leak into vrf-alpha (alone, this causes asymmetric TIMEOUT because replies drop in vrf-beta!):
/ip/route/add dst-address=10.33.200.0/24 gateway=10.33.13.2@vrf-beta routing-table=vrf-alpha comment="Leak-Shared-to-Alpha"

# 3. Symmetric return leak into vrf-beta (completes round-trip while keeping 192.168.100.0/24 isolated):
/ip/route/add dst-address=10.33.12.0/30 gateway=ether2@vrf-alpha routing-table=vrf-beta comment="Leak-Return-to-Alpha"
/ip/route/print where routing-table=vrf-alpha || routing-table=vrf-beta
```

### 4. Dedicated Management VRF & VRF-Aware Services/Tools

```routeros
# Bind out-of-band management interface to vrf-mgmt:
/ip/vrf/add name=vrf-mgmt interfaces=bridge-oob comment="OOB-Management-VRF"
/ip/route/print where routing-table=vrf-mgmt

# Audit the VRF column on management daemons (all default to main until explicitly bound!):
/ip/service/print
# Production rule: enable Safe Mode BEFORE binding /ip/service ssh/winbox vrf=vrf-mgmt and moving mgmt interface!

# VRF-aware diagnostics & clean export:
/tool/traceroute 192.168.100.1 vrf=vrf-alpha count=1 max-hops=3
/tool/traceroute 10.33.200.1 vrf=vrf-beta count=1 max-hops=3
/ip/vrf/export
/ip/route/export
```


---

## Lesson 34: Dual-WAN Failover with Recursive Routes & Netwatch (Stage 7)

**Lab Topology (CHR 7.25.3):** `isp-a` (`10.34.10.1/30`, canary `203.0.113.1/32`, Netwatch probe `203.0.113.11/32`) <-> `edge-rtr` (`ether2: 10.34.10.2/30`, `ether3: 10.34.20.2/30`, `bridge-lan: 192.168.34.1/24`) <-> `isp-b` (`10.34.20.1/30`, canary `203.0.113.2/32`, shared target `198.51.100.10/32`).

### 1. Failure-First: Why Naive `check-gateway=ping` Breaks During Upstream Brownouts

```routeros
# Naive floating static defaults (DO NOT rely on this alone in production):
/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.10.1 distance=1 check-gateway=ping comment="WAN1-Naive"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.20.1 distance=2 check-gateway=ping comment="WAN2-Naive"

# Simulate upstream ISP-A outage on isp-a (10.34.10.1 stays UP & pingable):
/ip/firewall/filter/enable [find where comment="sim-isp-a-outage"]

# Proof on edge-rtr: local gateway still pings, WAN1 stays Active (As), real app blackholes (100% loss):
/ping 10.34.10.1 count=3
/ip/route/print where dst-address=0.0.0.0/0
/ping 198.51.100.10 count=3
```

**Why it fails:** `check-gateway=ping` on a direct gateway only tests the first hop (`10.34.10.1`). When your ISP's upstream core fails while your local CPE/modem remains powered on, RouterOS keeps `WAN1-Naive` active (`As`) and never fails over to `WAN2-Naive`.

### 2. Script-Free Recursive Failover (`scope=10` & `target-scope=11`)

```routeros
# Clear naive routes first:
/ip/route/remove [find where static]

# Layer 2 — Pin upstream /32 canary IPs directly to each ISP (scope=10, target-scope=10):
/ip/route/add dst-address=203.0.113.1/32 gateway=10.34.10.1 scope=10 target-scope=10 comment="Canary-ISP-A"
/ip/route/add dst-address=203.0.113.2/32 gateway=10.34.20.1 scope=10 target-scope=10 comment="Canary-ISP-B"

# Layer 3 — Recursive default routes (target-scope=11 >= canary scope=10):
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 distance=1 check-gateway=ping target-scope=11 comment="WAN1-Recursive"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 distance=2 check-gateway=ping target-scope=11 comment="WAN2-Recursive"

# Verify recursive immediate-gw resolution:
/ip/route/print detail where static
```

**How it works:** In RouterOS v7, a recursive route resolves through any route whose `scope <= target-scope`. Setting the pinned canary routes to `scope=10 target-scope=10` lets them resolve via connected WAN subnets (`scope=10`), while `target-scope=11` on the `0.0.0.0/0` routes resolves `immediate-gw=10.34.10.1%ether2`. When `203.0.113.1` stops answering two 10-second pings, `WAN1-Recursive` flips to `Is` (Inactive Static) and `WAN2-Recursive` (`distance=2`) automatically becomes `As`.

### 3. RouterOS v7 Netwatch (`type=icmp`) + Anti-Flap Blackhole Guard

```routeros
# Clean routes and add WAN1/WAN2 defaults:
/ip/route/remove [find where static]
/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.10.1 distance=1 comment="WAN1-Netwatch"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.34.20.1 distance=2 comment="WAN2-Netwatch"

# Pin Netwatch probe host via ISP-A + mandatory distance=254 blackhole anti-leak route:
/ip/route/add dst-address=203.0.113.11/32 gateway=10.34.10.1 distance=1 comment="NW-Probe-ISP-A"
/ip/route/add dst-address=203.0.113.11/32 blackhole distance=254 comment="NW-Probe-Anti-Leak"

# Add RouterOS v7 Netwatch type=icmp monitor with loss threshold & automated scripts:
/tool/netwatch/add type=icmp host=203.0.113.11 interval=3s timeout=1s packet-count=3 packet-interval=200ms thr-loss-percent=85% \
  down-script={/ip/route/set [find where comment="WAN1-Netwatch"] distance=10; :log warning "NETWATCH: ISP-A DOWN -> switched to ISP-B"} \
  up-script={/ip/route/set [find where comment="WAN1-Netwatch"] distance=1; :log info "NETWATCH: ISP-A UP -> restored primary"} \
  comment="Monitor-ISP-A"

# Verify Netwatch state, active route & logs:
/tool/netwatch/print detail
/ip/route/print where dst-address=0.0.0.0/0
/log/print where message~"NETWATCH"
```

**Why the `distance=254` blackhole is mandatory:** If `ether2` goes down physically, `NW-Probe-ISP-A` becomes inactive. Without the `distance=254` blackhole fallback, the Netwatch ICMP probe would fall through to `WAN2-Netwatch` (`0.0.0.0/0`), receive replies via ISP-B, falsely declare ISP-A `up`, and trigger infinite route flapping.

---

## Lesson 35 — Stage 7 Finale: PCC Load Balancing & Failover

### 1. Dual FIB Tables, Masquerade NAT & Safe FastTrack Exclusion

```routeros
# Declare both custom FIB routing tables:
/routing/table/add name=to-isp-a fib
/routing/table/add name=to-isp-b fib

# Masquerade outbound traffic on both WAN interfaces:
/ip/firewall/nat/add chain=srcnat out-interface=ether2 action=masquerade comment="NAT-ISP-A"
/ip/firewall/nat/add chain=srcnat out-interface=ether3 action=masquerade comment="NAT-ISP-B"

# CRITICAL: Exclude PCC-marked connections from FastTrack so mangle prerouting is never bypassed!
/ip/firewall/filter/add chain=forward connection-state=established,related connection-mark=no-mark action=fasttrack-connection comment="SAFE-FASTTRACK-UNMARKED-ONLY"
/ip/firewall/filter/add chain=forward connection-state=established,related action=accept comment="Accept-Est-Rel"
```

**Why `connection-mark=no-mark` is mandatory:** FastTracked packets skip the mangle `prerouting` chain. Without this guard, established packets belonging to `to-isp-b` lose their routing mark and fall back into the `main` table (`ISP-A`), skewing load balance and breaking sticky TLS/banking sessions.

### 2. 4-Stage RouterOS v7 PCC Mangle Pipeline

```routeros
# Stage 1: Accept connected WAN subnets so management traffic stays local
/ip/firewall/mangle/add chain=prerouting dst-address=10.35.10.0/30 in-interface=ether4 action=accept comment="Accept-WAN1-Subnet"
/ip/firewall/mangle/add chain=prerouting dst-address=10.35.20.0/30 in-interface=ether4 action=accept comment="Accept-WAN2-Subnet"

# Stage 2: Inbound WAN stickiness (replies exit the exact ISP they entered on)
/ip/firewall/mangle/add chain=prerouting in-interface=ether2 connection-mark=no-mark action=mark-connection new-connection-mark=isp-a-conn passthrough=yes comment="In-WAN1-Sticky"
/ip/firewall/mangle/add chain=prerouting in-interface=ether3 connection-mark=no-mark action=mark-connection new-connection-mark=isp-b-conn passthrough=yes comment="In-WAN2-Sticky"

# Stage 3: Deterministic PCC classification (both-addresses 2/0 and 2/1; passthrough=yes)
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=isp-a-conn passthrough=yes comment="PCC-2-0-To-ISP-A"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=isp-b-conn passthrough=yes comment="PCC-2-1-To-ISP-B"

# Stage 4: Translate connection marks to routing marks (prerouting + output; passthrough=no)
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-a-conn action=mark-routing new-routing-mark=to-isp-a passthrough=no comment="Route-To-ISP-A"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-b-conn action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Route-To-ISP-B"
/ip/firewall/mangle/add chain=output connection-mark=isp-a-conn action=mark-routing new-routing-mark=to-isp-a passthrough=no comment="Out-To-ISP-A"
/ip/firewall/mangle/add chain=output connection-mark=isp-b-conn action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Out-To-ISP-B"
```

### 3. Cross-Backed Recursive Failover Routes & Live Verification

```routeros
# Pinned recursive canaries (scope=10, target-scope=10):
/ip/route/add dst-address=203.0.113.1/32 gateway=10.35.10.1 scope=10 target-scope=10 comment="Canary-ISP-A"
/ip/route/add dst-address=203.0.113.2/32 gateway=10.35.20.1 scope=10 target-scope=10 comment="Canary-ISP-B"

# Main + Cross-Backed PCC FIB defaults (distance=1 primary, distance=2 cross-ISP backup):
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=1 scope=30 target-scope=11 comment="Main-Primary-ISP-A"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=2 scope=30 target-scope=11 comment="Main-Backup-ISP-B"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=1 scope=30 target-scope=11 routing-table=to-isp-a comment="PCC-A-Primary"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=2 scope=30 target-scope=11 routing-table=to-isp-a comment="PCC-A-Failover-To-B"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=1 scope=30 target-scope=11 routing-table=to-isp-b comment="PCC-B-Primary"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=2 scope=30 target-scope=11 routing-table=to-isp-b comment="PCC-B-Failover-To-A"

# Verify tables, mangle split, active failover routes & export:
/routing/table/print
/ip/firewall/mangle/print stats
/ip/route/print where static
/export file=edge_rtr_lesson35; /file/print where name~"edge_rtr_lesson35"
```

**What the Lesson 35 recording shows (CHR 7.25.3):** With the naive FastTrack rule, FastTrack grabs 24 packets and the upstream counters read 10 packets on ISP-A and 6 on ISP-B. After adding `connection-mark=no-mark`, FastTrack shows 0 packets and the counters again read 10 on ISP-A and 6 on ISP-B. In the later mangle demo, the upstream counters read 8 on ISP-A and 8 on ISP-B. The exact split varies from run to run because PCC hashes each connection; what matters is that both WANs carry traffic. During the upstream ISP-A blackout, all 8 LAN flows pass with 0% loss, and the counters read ISP-A = 0 and ISP-B = 16. After ISP-A recovers, both counters climb together again.

---

## Lesson 36 — Single-Area OSPF v2 in RouterOS v7: Instances, Areas & Templates (Stage 8)

Lesson files: [`stage-08-ospf/lesson-36-single-area-ospf-v2/`](stage-08-ospf/lesson-36-single-area-ospf-v2/). With static routing, every remote network needs a route and a return route written by hand. OSPF routers share descriptions of their links, build the same link-state database, and each calculates its own shortest paths.

### 1. Baseline Addressing on r1, r2 and r3

The three routers form a triangle. Apply only the block for the matching router, on a fresh lab router. ether1 remains the QEMU management interface.

```routeros
# r1
/interface/bridge/add name=lo comment="Loopback-Router-ID"
/ip/address/add address=10.255.36.1/32 interface=lo comment="Loopback"
/ip/address/add address=10.36.12.1/30 interface=ether2 comment="To-r2"
/ip/address/add address=10.36.13.1/30 interface=ether3 comment="To-r3"
/ip/address/add address=192.168.36.1/24 interface=ether4 comment="LAN"

# r2
/interface/bridge/add name=lo comment="Loopback-Router-ID"
/ip/address/add address=10.255.36.2/32 interface=lo comment="Loopback"
/ip/address/add address=10.36.12.2/30 interface=ether2 comment="To-r1"
/ip/address/add address=10.36.23.1/30 interface=ether3 comment="To-r3"
/ip/address/add address=192.168.37.1/24 interface=ether4 comment="LAN"

# r3
/interface/bridge/add name=lo comment="Loopback-Router-ID"
/ip/address/add address=10.255.36.3/32 interface=lo comment="Loopback"
/ip/address/add address=10.36.13.2/30 interface=ether2 comment="To-r1"
/ip/address/add address=10.36.23.2/30 interface=ether3 comment="To-r2"
/ip/address/add address=192.168.38.1/24 interface=ether4 comment="LAN"

# Check the baseline on r1:
/system/resource/print
/ip/address/print
/ip/route/print
/ping 192.168.38.1 src-address=192.168.36.1 count=3
```

- `/interface/bridge/add name=lo` creates a bridge with no ports. Its address stays up even if a physical link goes down, which makes it a stable router ID.
- Each /30 connects two routers and uses four addresses: network, two usable router addresses, and broadcast.
- The ping uses r1's LAN address as its source. Before OSPF, it is expected to fail because r1 has no route to 192.168.38.0/24.

### 2. RouterOS v6 Syntax and the Configuration Order Trap

Run on r1 before creating any OSPF configuration:

```routeros
# Old RouterOS v6 network statement:
/routing/ospf/network/add network=10.36.12.0/30 area=backbone

# Template created before its area:
/routing/ospf/interface-template/add area=backbone interfaces=ether2
```

Both commands are expected to fail. RouterOS v7 replaced `/routing ospf network` with interface templates. The second command refers to an area named `backbone`, which must exist first. Exact error messages on CHR 7.25.3: `syntax error (line 1 column 22)` for `/routing/ospf/network/add`, and `input does not match any value of area (/routing/ospf/interface-template/add (area); line 1)` for adding a template before the `backbone` area exists.

### 3. Create the Instance, Area and Interface Templates

```routeros
# r1
/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.36.1
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2
/routing/ospf/interface-template/add area=backbone interfaces=ether2,ether3
/routing/ospf/interface-template/add area=backbone interfaces=lo,ether4 passive

# r2
/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.36.2
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2
/routing/ospf/interface-template/add area=backbone interfaces=ether2,ether3
/routing/ospf/interface-template/add area=backbone interfaces=lo,ether4 passive

# r3
/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.36.3
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2
/routing/ospf/interface-template/add area=backbone interfaces=ether2,ether3
/routing/ospf/interface-template/add area=backbone interfaces=lo,ether4 passive

# Optional checks on r1 before configuring r2 and r3:
/routing/ospf/instance/print detail
/routing/ospf/area/print detail
/routing/ospf/interface-template/print detail
/routing/ospf/interface/print
/routing/ospf/neighbor/print
```

- **Instance:** `name=ospf-v2` is a local label. `version=2` selects OSPF for IPv4. `router-id` explicitly sets the unique identifier; changing it to the matching router's loopback keeps each router distinct.
- **Area:** `instance=ospf-v2` attaches the area to that instance. `area-id=0.0.0.0` is the backbone. Every link in this lab belongs to this single area.
- **Active template:** `area=backbone` and `interfaces=ether2,ether3` enable OSPF on the links to the other routers, where Hello packets discover neighbors.
- **Passive template:** `interfaces=lo,ether4 passive` advertises the loopback and LAN without sending Hellos or forming adjacencies there.
- With only r1 configured, the neighbor list is expected to be empty because no neighboring router answers its Hellos.

### 4. Verify Neighbors, Link-State Database and Routes

Allow the adjacencies to form, then run:

```routeros
# On each router:
/routing/ospf/neighbor/print detail
/routing/ospf/interface/print detail

# On r1:
/routing/ospf/lsa/print
/ip/route/print where ospf
/ping 192.168.38.1 src-address=192.168.36.1 count=3
/tool/traceroute 10.255.36.3 count=1
```

- `neighbor print` is expected to show two neighbors in the **Full** state, meaning their link-state databases are synchronized.
- `lsa print` shows the link-state database. Each router in the area originates a router LSA describing its own links; expected router IDs are 10.255.36.1, 10.255.36.2 and 10.255.36.3.
- `/ip/route/print where ospf` filters the routing table to OSPF routes. Expected flags are **DAo**: dynamic, active, OSPF, with distance 110.
- The ping and traceroute test the path from r1 to r3. The direct path is expected to use 10.36.13.2 through r1 ether3.

### 5. Cut and Restore the Direct r1–r3 Link

```routeros
# On r1:
/interface/ethernet/disable ether3
/routing/ospf/neighbor/print
/ip/route/print where ospf
/tool/traceroute 10.255.36.3 count=1
/ping 192.168.38.1 src-address=192.168.36.1 count=3

# Restore the link on r1:
/interface/ethernet/enable ether3
/routing/ospf/neighbor/print
/ip/route/print where ospf and dst-address=192.168.38.0/24
```

Disabling ether3 removes the direct link. OSPF recalculates paths when it learns that the link is down; if Hellos simply stop arriving, the default dead interval is 40 seconds (Hello packets are sent every 10 seconds by default on broadcast links). Verified result: disabling `ether3` on `r1` converges in ~3.2s (local link-down trigger), moving `192.168.38.0/24` to `r2` via `10.36.12.2%ether2` with 0% ping loss (TTL 63) and a 2-hop traceroute (`10.36.12.2` -> `10.255.36.3`). Re-enabling `ether3` restores the direct path via `10.36.13.2%ether3` in ~15.7s.

### 6. Match Interfaces by Network and Export

```routeros
# On r3, add a template matching the link toward r2 by address:
/routing/ospf/interface-template/add area=backbone networks=10.36.23.0/30 comment="by-network"
/routing/ospf/interface-template/print detail
/routing/ospf/interface/print detail
/routing/ospf/neighbor/print

# On each router:
# r1
/export file=r1_lesson36
# r2
/export file=r2_lesson36
# r3
/export file=r3_lesson36

/file/print
```

`networks=10.36.23.0/30` selects interfaces whose addresses fall within that subnet, so the template does not depend on an interface name. The command above adds this template alongside the existing one.

Alternative for replacing the interface match on r3, as planned for the recorded demo:

```routeros
/routing/ospf/interface-template/set [find interfaces="ether2,ether3"] interfaces=ether2
/routing/ospf/interface-template/add area=backbone networks=10.36.23.0/30
```

### 7. Production Firewall Check

On a router whose input chain drops unsolicited traffic, allow OSPF from neighboring routers before the drop rule. OSPF is IP protocol 89, not TCP or UDP. Adjust the interfaces to match the router:

```routeros
/ip/firewall/filter/add chain=input protocol=ospf in-interface=ether2 action=accept comment="Accept OSPF from ether2" place-before=0
/ip/firewall/filter/add chain=input protocol=ospf in-interface=ether3 action=accept comment="Accept OSPF from ether3" place-before=0
```

These firewall commands are production reference rules (not required on the default CHR lab firewall).

### 8. Lab Scripts in Visual Studio Code

Open the course repository in Visual Studio Code and run these from its integrated terminal:

```bash
cd stage-08-ospf/lesson-36-single-area-ospf-v2

# Check the three running routers without changing them:
python3 lablib36.py --status
python3 run_gt36.py --verify

# Reuse the running routers for the complete test sequence:
python3 run_gt36.py --keep
```

Running `python3 run_gt36.py` without arguments creates fresh lab disks and boots all three routers, replacing the existing Lesson 36 lab state.

---

## Lesson 37 — OSPF Network Types, DR/BDR Election, Cost Tuning & ECMP (Stage 8)

Three MikroTik CHR 7.25.3 routers. ether2 of each router joins one broadcast segment, 10.37.123.0/24 (r1 .1, r2 .2, r3 .3). Point-to-point links: r1 ether3 to r2 ether3 (10.37.12.0/30), r1 ether4 to r3 ether3 (10.37.13.0/30), r2 ether4 to r3 ether4 (10.37.23.0/30). Loopbacks and router IDs: 10.255.37.1, 10.255.37.2, 10.255.37.3. All links are in backbone area 0.0.0.0.

### 1. Baseline OSPF with One Template per Interface

```routeros
# On each router (router-id 10.255.37.2 on r2, 10.255.37.3 on r3):
/routing ospf instance add name=ospf-v2 version=2 router-id=10.255.37.1
/routing ospf area add name=backbone area-id=0.0.0.0 instance=ospf-v2
/routing ospf interface-template add area=backbone interfaces=ether2
/routing ospf interface-template add area=backbone interfaces=ether3
/routing ospf interface-template add area=backbone interfaces=ether4
/routing ospf interface-template add area=backbone interfaces=lo passive
```

- Use one template per interface. A single template listing `interfaces=ether2,ether3,ether4` is not matched by `[find interfaces=ether3]`, so a later set on that interface is silently skipped.
- By default every OSPF interface uses the broadcast network type, so OSPF elects a DR and BDR even on a link with only two routers.

### 2. Point-to-Point Network Type on Both Ends

```routeros
# On r1, r2 and r3:
/routing ospf interface-template set [find interfaces=ether3] type=ptp
/routing ospf interface-template set [find interfaces=ether4] type=ptp
/routing ospf interface print detail
```

- A link with only two routers can use `type=ptp`, which skips the DR/BDR election. After the change, the point-to-point sides show `state=ptp type=ptp`.
- The broadcast segment on ether2 stays `type=broadcast`.

### 3. Failure First: Network-Type Mismatch

```routeros
# On r3 only, while r1 ether4 stays type=ptp:
/routing ospf interface-template set [find interfaces=ether3] type=broadcast
/routing ospf neighbor print detail
/routing route print detail where dst-address=10.255.37.3/32

# Fix on r3:
/routing ospf interface-template set [find interfaces=ether3] type=ptp
```

- Verified: the neighbor on the r1-r3 link still reaches Full, but r1 describes the link as point-to-point while r3 describes it as a transit network. OSPF stops using the direct link, and r1 reaches 10.255.37.3/32 only through the broadcast segment (gateway `10.37.123.3%ether2`). Pings still succeed, so the problem is easy to miss.
- After the fix, r1 again has both gateways, `10.37.123.3%ether2` and `10.37.13.2%ether4` (ECMP, ospf.metric 2). Set the same network type at both ends.

### 4. DR/BDR Election and Priority

```routeros
/routing ospf interface print detail
/routing ospf neighbor print detail
/routing ospf lsa print where type=network

# On r1: prefer r1 as DR
/routing ospf interface-template set [find interfaces=ether2] priority=200
# On r3: never DR or BDR
/routing ospf interface-template set [find interfaces=ether2] priority=0

# Run the election again: on r1, r2 and r3
/interface ethernet disable ether2
/interface ethernet enable ether2
```

- Verified default election on ether2: r3 is DR (highest router ID, 10.255.37.3), r2 is BDR, r1 is DROther, all at the default priority 128. The network LSA for the segment is originated by r3 with id 10.37.123.3.
- Highest priority wins, then highest router ID. The election is not preemptive: right after the priority change, r2 was DR, r1 BDR and r3 DROther.
- Verified after bouncing ether2: r1 is DR (priority 200), r2 is BDR, r3 is DROther (priority 0). Neighbors show `dr=10.37.123.1 bdr=10.37.123.2`, and the network LSA is originated by r1 with id 10.37.123.1.

### 5. Cost Tuning

```routeros
# On r1, r2 and r3:
/routing ospf interface-template set [find interfaces=ether2] cost=100
/routing route print detail where dst-address=10.255.37.3/32
/tool traceroute 10.255.37.3 count=1

# Restore on r1, r2 and r3:
/routing ospf interface-template set [find interfaces=ether2] cost=1
```

- Verified: with default costs, r1 reaches 10.255.37.3/32 through two equal paths, `10.37.123.3%ether2` and `10.37.13.2%ether4` (ospf.metric 2). With the segment at cost 100, only `10.37.13.2%ether4` remains.
- The default interface cost is 1 on every link speed. Cost applies to traffic leaving the interface, so change it at both ends.

### 6. ECMP with Two Equal-Cost Paths

```routeros
# r1: direct link to r3 costs 2
/routing ospf interface-template set [find interfaces=ether4] cost=2
# r3: direct link to r1 costs 2
/routing ospf interface-template set [find interfaces=ether3] cost=2
# On r1, r2 and r3: segment costs 5, so it is not cheaper
/routing ospf interface-template set [find interfaces=ether2] cost=5
# The path through r2 stays at cost 1 + 1

/ip route print detail where dst-address=10.255.37.3/32
# Reverse check on r3:
/ip route print detail where dst-address=10.255.37.1/32

# Export the final configuration:
/export file=r1_lesson37
/file print
```

- Verified on r1: 10.255.37.3/32 has two gateways, `10.37.13.2%ether4` (direct to r3) and `10.37.12.2%ether3` (through r2), both ospf.metric 3, flagged `DAo+`.
- Reverse on r3: 10.255.37.1/32 via `10.37.23.2%ether4` and `10.37.13.1%ether3`.
- ECMP only happens when the total costs are exactly equal.

### 7. Lab Scripts in Visual Studio Code

```bash
cd stage-08-ospf/lesson-37-ospf-network-types-dr-bdr-cost-ecmp

# Check the three running routers and their OSPF state without changing them:
python3 lablib37.py --status

# Fresh boot and the complete Lesson 37 test sequence:
python3 run_gt37.py
```

## Lesson 38 — Multi-Area OSPF: ABRs, ASBRs, Stub/NSSA Areas & Summarization (Stage 8)

Three MikroTik CHR 7.25.3 routers form a chain. r1 ether2 (10.38.12.1/30) connects to r2 ether2 (10.38.12.2/30) in backbone area 0.0.0.0. r2 ether3 (10.38.23.1/30) connects to r3 ether2 (10.38.23.2/30) in area 0.0.0.1. Router IDs and loopbacks are 10.255.38.1, 10.255.38.2 and 10.255.38.3. r3 has four LANs, lan0 to lan3, addressed 10.38.1.1/24 through 10.38.4.1/24.

r2 connects both areas, so it is the area border router (ABR). A router that redistributes routes from outside OSPF is an autonomous system boundary router (ASBR). Areas limit the spread of router and network LSAs; the ABR advertises inter-area prefixes between them.

Files: [Lesson 38 lab folder](stage-08-ospf/lesson-38-multi-area-ospf-abr-asbr-stub-nssa/). The exported router files show the final NSSA state.

### 1. Connect the Backbone to Area 1

```routeros
# r1
/system/resource/print
# r2
/ip/address/print
# r3
/ip/address/print
# r1
/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.38.1
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2
/routing/ospf/interface-template/add area=backbone interfaces=ether2 type=ptp
/routing/ospf/interface-template/add area=backbone interfaces=lo passive
# r2
/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.38.2
/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2
/routing/ospf/area/add name=area1 area-id=0.0.0.1 instance=ospf-v2 type=default
/routing/ospf/interface-template/add area=backbone interfaces=ether2 type=ptp
/routing/ospf/interface-template/add area=area1 interfaces=ether3 type=ptp
/routing/ospf/interface-template/add area=backbone interfaces=lo passive
# r3
/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.38.3
/routing/ospf/area/add name=area1 area-id=0.0.0.1 instance=ospf-v2 type=default
/routing/ospf/interface-template/add area=area1 interfaces=ether2 type=ptp
/routing/ospf/interface-template/add area=area1 interfaces=lo passive
/routing/ospf/interface-template/add area=area1 interfaces=lan0 passive
/routing/ospf/interface-template/add area=area1 interfaces=lan1 passive
/routing/ospf/interface-template/add area=area1 interfaces=lan2 passive
/routing/ospf/interface-template/add area=area1 interfaces=lan3 passive
# r2
/routing/ospf/neighbor/print detail
# r2
/routing/ospf/lsa/print
# r2
/routing/ospf/lsa/print detail where type=inter-area-prefix
# r1
/ip/route/print detail where ospf
# r3
/ip/route/print detail where ospf
# r3
/ping 10.255.38.1 count=3 src-address=10.38.1.1
# r1
/ping 10.38.4.1 count=3
```

- Create the OSPF instance first, then its areas, then one interface template per interface. Use point-to-point templates at both ends of each link.
- Passive templates advertise the loopbacks and LANs without forming OSPF neighbors on those interfaces.
- In the backbone, r2's router LSA carries bits=B, identifying r2 as an ABR. Inter-area-prefix (type 3) LSAs carry summaries in both directions.
- Verify reachability with the sourced ping from r3's LAN address 10.38.1.1 to r1's loopback, and with r1's ping to 10.38.4.1.

### 2. Summarize Area 1 and Redistribute External Routes

```routeros
# r2
/routing/ospf/area/range/add area=area1 prefix=10.38.0.0/22 advertise=yes
# r1
/ip/route/print detail where ospf
# r1
/routing/ospf/lsa/print detail where type=inter-area-prefix
# r1
/ping 10.38.2.1 count=3
# r2
/routing/ospf/area/range/set [find prefix=10.38.0.0/22] advertise=no
# r1
/ip/route/print detail where ospf
# r2
/routing/ospf/area/range/remove [find]
# r1
/ip/route/print detail where ospf
# r1
/ip/route/add dst-address=172.16.38.0/24 blackhole comment=External-Net-A
/ip/route/add dst-address=172.16.39.0/24 blackhole comment=External-Net-B
/routing/ospf/instance/set [find name=ospf-v2] redistribute=static
# r3
/ip/route/print detail where ospf
# r3
/routing/ospf/lsa/print detail where type=external
# r3
/routing/ospf/lsa/print detail where type=inter-area-router
# r1
/routing/filter/rule/add chain=ospf-out rule="set ospf-ext-type type2; set ospf-ext-metric 50; accept"
/routing/ospf/instance/set [find name=ospf-v2] out-filter-chain=ospf-out
# r2
/routing/ospf/lsa/print detail where type=external
```

- The range 10.38.0.0/22 covers 10.38.0.0 through 10.38.3.255. r1 learns one summary for 10.38.1.0/24, 10.38.2.0/24 and 10.38.3.0/24, while 10.38.4.0/24 remains a separate route.
- In an earlier attempt, adding the range's own network 10.38.0.0/24 to area 1 caused the backbone to receive 10.38.0.0/24 instead of the expected summary. Keep that network out of the area or choose a range that does not collide.
- advertise=no suppresses the summary and its component networks. Removing the range restores the individual routes.
- Blackhole static routes represent external networks. redistribute=static makes r1 an ASBR, and r1 originates type 5 external LSAs. r2 originates an inter-area-router (type 4) LSA into area 1 so r3 can locate the ASBR.
- The output filter rewrites external routes as type 2 with metric 50. Attach it to the OSPF instance with out-filter-chain.

### 3. Area-Type Mismatch, Stub and Totally Stubby Areas

```routeros
# r2
/routing/ospf/area/set [find name=area1] type=stub default-cost=10
# r2
/routing/ospf/neighbor/print detail
# r3
/routing/ospf/neighbor/print detail
# r3
/ip/route/print detail where ospf
# r2
/log/print where message~"mismatch"
# r3
/routing/ospf/area/set [find name=area1] type=stub
# r2
/routing/ospf/neighbor/print detail
# r3
/ip/route/print detail where ospf
# r3
/routing/ospf/lsa/print detail
# r2
/routing/ospf/area/set [find name=area1] !default-cost
# r3
/ip/route/print detail where ospf
# r3
/ping 172.16.38.1 count=2
# r2
/routing/ospf/area/set [find name=area1] default-cost=10
# r3
/ip/route/print detail where ospf
# r2
/routing/ospf/area/set [find name=area1] no-summaries
# r3
/ip/route/print detail where ospf
# r3
/routing/ospf/lsa/print
# r3
/ping 10.255.38.1 count=2
```

- Every router in an area must use the same area type. Changing only r2 to stub drops the neighbor, and r2 logs an external capability mismatch. Setting the same type on r3 restores the adjacency.
- A stub area blocks external type 5 LSAs but still receives inter-area summaries. default-cost=10 on the ABR injects a default route.
- Unsetting default-cost removes that default route, and r3's ping to an external network reports no route. Restore default-cost afterward.
- no-summaries on the ABR makes the area totally stubby: r3 also loses the inter-area routes and relies on the default route.

### 4. Fresh NSSA and Type 7 Translation

```routeros
# r2 and r3, on fresh routers, after creating the OSPF instance:
/routing/ospf/area/add name=area1 area-id=0.0.0.1 instance=ospf-v2 type=nssa
```

```routeros
# r2
/routing/ospf/area/print detail
# r2
/routing/ospf/neighbor/print detail
# r3
/ip/route/add dst-address=192.168.38.0/24 blackhole comment=Branch-External-Net
/routing/ospf/instance/set [find name=ospf-v2] redistribute=static
# r3
/routing/ospf/lsa/print detail where type=nssa
# r1
/routing/ospf/lsa/print detail where type=external
# r1
/ip/route/print detail where ospf
# r3
/routing/ospf/lsa/print where type=external
# r3
/ip/route/print detail where ospf
# r2
/routing/ospf/area/set [find name=area1] nssa-translator=no
# r1
/routing/ospf/lsa/print where type=external
# r2
/routing/ospf/area/set [find name=area1] nssa-translator=yes
# r1
/routing/ospf/lsa/print where type=external
# r2
/export file=r2_lesson38
# r1
/export file=r1_lesson38
# r3
/export file=r3_lesson38
# r2
/file/print
```

- Start a fresh lab with area 1 created as an NSSA on both r2 and r3. Configure the instances, backbone and interface templates as in the first section, using type=nssa when creating area 1.
- In RouterOS 7.25.3, when area 1 was changed from stub and totally stubby to NSSA, r3 still originated its type 7 LSA, but r2 did not translate it, even with nssa-translator=yes. Creating area 1 as an NSSA from the beginning translated the route.
- r3's type 7 LSA carries options=NP. r2 translates it into a type 5 LSA; r1 sees forwarding address 10.38.4.1 and metric 3.
- On r2, nssa-translator=no withdraws the translated type 5, and nssa-translator=yes restores it. In this lab, returning to candidate after disabling translation did not restore it.
- Save each router's configuration with /export file=... and list the resulting files.

## Lesson 39 — OSPF Auth, Passive Interfaces, BFD Failover & Fixing Stuck Neighbors (Stage 8)

Verified on MikroTik CHR 7.25.3.

### Lab topology

The three routers form a triangle of point-to-point links in backbone area 0.0.0.0:

- r1 ether2 10.39.12.1/30 to r2 ether2 10.39.12.2/30.
- r2 ether3 10.39.23.1/30 to r3 ether2 10.39.23.2/30.
- r1 ether3 10.39.13.1/30 to r3 ether3 10.39.13.2/30 (direct link).
- Loopbacks and router IDs are 10.255.39.1, 10.255.39.2 and 10.255.39.3. r3 advertises the user LAN, lan0, 192.168.39.0/24.

Lab files: stage-08-ospf/lesson-39-ospf-auth-passive-bfd-stuck-neighbors/.

### MTU and area mismatches

```routeros
# r3
/interface/ethernet/set [find name=ether3] mtu=1400
# r1
/routing/ospf/neighbor/print detail
# r3
/routing/ospf/neighbor/print detail
/log/print where message~"mtu"
# r1
/ip/route/print where dst-address=10.255.39.3/32
/ping 10.255.39.3 count=2
/interface/print where name=ether3
# r3
/interface/print where name=ether3
/interface/ethernet/set [find name=ether3] mtu=1500
# r1
/routing/ospf/neighbor/print
/ip/route/print where dst-address=10.255.39.3/32
# r2
/routing/ospf/area/add name=area1 area-id=0.0.0.1 instance=ospf-v2
/routing/ospf/interface-template/set [find interfaces=ether3] area=area1
/routing/ospf/neighbor/print detail
# r3
/routing/ospf/neighbor/print detail
# r2
/routing/ospf/interface/print detail where interface=ether3
/routing/ospf/interface-template/set [find interfaces=ether3] area=backbone
/routing/ospf/area/remove [find name=area1]
/routing/ospf/neighbor/print detail
```

With r3 ether3 at MTU 1400 and r1 ether3 at 1500, r1 stopped in Exchange and r3 in ExStart. r3 logged `dropping DD from - mtu size too large`. r1 reached r3 through r2, so a successful ping alone did not reveal the fault. Restoring MTU 1500 returned the adjacency to Full.

When r2 moved its ether3 into area 1, r2 immediately lost the neighbor. r3 briefly showed Init and then removed the neighbor at timeout. Returning r2 ether3 to the backbone restored Full.

### Passive interfaces and authentication

```routeros
# r3
/routing/ospf/interface-template/set [find interfaces=lo,lan0] passive
/routing/ospf/interface/print detail
# r1
/ip/route/print where dst-address=192.168.39.0/24
/ping 192.168.39.1 count=2
/routing/ospf/interface-template/set [find interfaces=ether2] auth=sha256 auth-key=Lab39-Key auth-id=1
/routing/ospf/interface/print detail where interface=ether2
/routing/ospf/neighbor/print detail
/log/print where message~"authentication failed"
# r2
/routing/ospf/interface-template/set [find interfaces=ether2] auth=sha256 auth-key=Lab39-Key auth-id=1
/routing/ospf/neighbor/print detail
/routing/ospf/interface-template/set [find interfaces=ether2] auth-key=WrongKey
# r1
/log/print where message~"sha mismatch"
# r2
/routing/ospf/interface-template/set [find interfaces=ether2] auth-key=Lab39-Key
# r1
/routing/ospf/interface-template/set [find interfaces=ether3] auth=sha256 auth-key=Lab39-Key auth-id=1
# r2
/routing/ospf/interface-template/set [find interfaces=ether3] auth=sha256 auth-key=Lab39-Key auth-id=1
# r3
/routing/ospf/interface-template/set [find interfaces=ether2] auth=sha256 auth-key=Lab39-Key auth-id=1
/routing/ospf/interface-template/set [find interfaces=ether3] auth=sha256 auth-key=Lab39-Key auth-id=1
/routing/ospf/interface/print detail
/routing/ospf/neighbor/print
```

r3 lan0 changed from designated router to passive. r1 still learned 192.168.39.0/24 and could ping 192.168.39.1.

With SHA-256 enabled only on r1, the r1–r2 adjacency disappeared after the dead interval. The logs showed `message has no authentication` and `type mismatch`. A wrong key produced `sha mismatch`. Restoring the matching key returned Full. The shared key above is only for this isolated lab.

### Silent failure without BFD

```routeros
# r1
/ip/firewall/filter/add chain=input in-interface=ether3 action=drop comment=silent-failure
/ip/firewall/filter/add chain=forward in-interface=ether3 action=drop comment=silent-failure
# r3
/ip/firewall/filter/add chain=input in-interface=ether3 action=drop comment=silent-failure
/ip/firewall/filter/add chain=forward in-interface=ether3 action=drop comment=silent-failure
# r1
/routing/ospf/neighbor/print
/ip/route/print where dst-address=10.255.39.3/32
/routing/ospf/neighbor/print
/ip/route/print where dst-address=10.255.39.3/32
# r3
/ip/firewall/filter/remove [find comment=silent-failure]
# r1
/ip/firewall/filter/remove [find comment=silent-failure]
```

The firewall rules dropped traffic received on ether3 while the interfaces stayed up. r1 timed out about 36 seconds after the failure and lost 70 of 100 pings sent every 500 ms before switching through r2. Disabling an interface is different: the other router can learn that the link is gone without waiting for the dead interval.

### Silent failure with BFD

```routeros
# r1
/routing/bfd/configuration/add interfaces=ether3 min-tx=150ms min-rx=150ms multiplier=3
/routing/ospf/interface-template/set [find interfaces=ether3 and area=backbone] use-bfd=yes
# r3
/routing/bfd/configuration/add interfaces=ether3 min-tx=150ms min-rx=150ms multiplier=3
/routing/ospf/interface-template/set [find interfaces=ether3 and area=backbone] use-bfd=yes
# r1
/routing/bfd/session/print detail
/ip/firewall/filter/add chain=input in-interface=ether3 action=drop comment=silent-failure
/ip/firewall/filter/add chain=forward in-interface=ether3 action=drop comment=silent-failure
# r3
/ip/firewall/filter/add chain=input in-interface=ether3 action=drop comment=silent-failure
/ip/firewall/filter/add chain=forward in-interface=ether3 action=drop comment=silent-failure
# r1
/ip/route/print where dst-address=10.255.39.3/32
/routing/ospf/neighbor/print
/log/print where message~"bfd down"
# r3
/ip/firewall/filter/remove [find comment=silent-failure]
# r1
/ip/firewall/filter/remove [find comment=silent-failure]
/routing/bfd/session/print
/routing/ospf/neighbor/print
/ip/route/print where dst-address=10.255.39.3/32
```

Both ends used min-tx=150ms, min-rx=150ms and multiplier=3, giving a hold time of 450 ms. Default BFD detection on this lab was 200 ms times 5, or 1 second. When the same silent failure occurred, r1 logged `bfd down` and lost 2 of 26 pings. The route through r2 was observed by polling at about 1.2 seconds. Enabling use-bfd briefly resets the OSPF adjacency; wait for Full before testing.

### Before production

- Change authentication on both ends of a link within the same maintenance window.
- Make user-facing interfaces passive, and allow OSPF and BFD through the firewall only where needed. BFD control packets use UDP port 3784.
- Test failover with a silent failure as well as a disabled interface.
- BFD uses processor time on both routers. Start with moderate timers and verify stability under load.
- Router exports hide authentication keys. Add auth-key to each authenticated template before importing an export.
- Run `python3 check_ospf39.py` from the lesson folder to check the live lab after completing the demo.

### How the configuration works

- **MTU:** Each database description packet advertises the sending interface's MTU. The receiver rejects a value larger than its own MTU, so the routers hear each other's Hellos but cannot finish synchronizing. Set the same MTU on both ends.
- **Area:** Hello packets carry the area ID. Routers that disagree on the area cannot form an adjacency. A missing neighbor therefore points first to the settings that Hellos must share.
- **Passive:** Making lan0 passive stops OSPF Hellos on the user LAN. The network remains part of OSPF and is advertised to the other routers through their active links.
- **Authentication:** With SHA-256, the router attaches a cryptographic value computed with the shared key. The receiving router computes the value with its own key and discards the packet if the authentication type is missing or the keys differ. Changing only one end therefore breaks the adjacency.
- **Default failure detection:** Without BFD, OSPF depends on its 40-second dead interval when packets disappear silently. Until that interval expires, r1 may continue sending traffic across the failed link.
- **BFD:** BFD sends independent control packets. Both ends negotiated 150 ms intervals, and three missed intervals give a 450 ms hold time. use-bfd=yes tells OSPF to react when that BFD session goes down. The firewall must allow BFD control packets, which use UDP port 3784, on the enabled link.

### Lab scripts

Run these commands from stage-08-ospf/lesson-39-ospf-auth-passive-bfd-stuck-neighbors/:

```bash
python3 lablib39.py --status
python3 run_gt39.py
python3 run_gt39.py --keep
python3 check_ospf39.py
```

lablib39.py --status checks existing routers. run_gt39.py boots a fresh lab and runs the test sequence; --keep reuses running routers. check_ospf39.py checks the final configured state.
