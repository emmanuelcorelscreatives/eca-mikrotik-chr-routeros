# Lesson 29: RouterOS Raw Table, Bogon Filtering & DDoS / SYN-Flood Defense

Stage 6 for **MikroTik CHR & RouterOS: From Basics to Advanced Networking** by **Emmanuel Corels** (**Emmanuel Corels Academy**).

## 3-Node CHR 7.25.3 Lab Topology

| Node | Role | Interfaces & Addressing |
|---|---|---|
| `wan-host` | Legitimate Peer & External Flood / Spoofed-Bogon Source | `ether2`: `203.0.113.1/30` (Legit Peer), `bridge-ext`: `198.51.100.77/32` (Attacker), spoofed bogons `10.99.99.10/32`, `192.0.2.55/32`, `100.64.5.5/32` |
| `edge-fw` | Perimeter firewall | `ether1`: MGMT (QEMU management), `ether2` (WAN): `203.0.113.2/30`, `ether3` (LAN): `10.60.10.1/24` |
| `lan-client` | Internal LAN host | `ether2`: `10.60.10.10/24`, gateway `10.60.10.1` |

## What You Prove Live
1. **Failure-first conntrack exhaustion:** with zero `/ip/firewall/raw` rules, spoofed bogons (`10.99.99.10`, `192.0.2.55`), a 50-packet rapid ICMP burst (`/ping interval=20ms count=50`), and a 15-request HTTP burst from `198.51.100.77` all allocate connection-tracking entries (baseline `2` -> `13`) before the filter table ever evaluates them.
2. **Pre-conntrack Raw table & 11-prefix `BOGONS` list:** drop `DDOS-ATTACKERS`, drop WAN bogons, drop malformed TCP flags (`fin,syn`, `syn,rst`, TCP NULL scan), rate-limit WAN ICMP with `dst-limit=5,10,src-address/10s`, and apply symmetric `action=notrack` for trusted LAN-to-WAN UDP/53 telemetry.
3. **Kernel SYN cookies, `SYN-FLOOD` jump chain, `connection-limit`, and `tarpit`:** enable `/ip/settings/set tcp-syncookies=yes`, jump new WAN TCP SYNs into `SYN-FLOOD`, enforce `connection-limit=8,32`, auto-ban flooders into dynamic `DDOS-ATTACKERS` (10m timeout), and hold TCP flooders in `action=tarpit`.
4. **Live verification, `/tool/torch`, and WebFig audit:** all 3 spoofed bogons 100% dropped (`RAW-DROP-WAN-BOGONS`: 9 pkts), ICMP burst 68% clamped (`RAW-DROP-ICMP-FLOOD`: 34 pkts), attacker `198.51.100.77` auto-banned and dropped before conntrack (`RAW-DROP-DDOS-LIST`: 21 pkts), conntrack back to `4`, legitimate peer `203.0.113.1` HTTP 200 OK, and `lan-client` `10.60.10.10` 0% loss.

## Files
- `edge_fw_lesson29.rsc` — Complete RouterOS v7.25.3 Raw table, `BOGONS` address list, SYN cookies, `SYN-FLOOD` chain, `connection-limit`, and `tarpit` config for `edge-fw`
- `lablib29.py` & `run_gt29.py` — 3-node QEMU CHR lab runner and ground-truth capture
- `ground_truth_outputs.txt` — 32 live command outputs captured before narration
