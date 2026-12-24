# Stage 5 — IPv4, DHCP, DNS & NAT (Complete Small-Office & ISP Edge NAT Router Build)

**Course:** MikroTik CHR & RouterOS: From Basics to Advanced Networking — *Emmanuel Corels Academy*
**Instructor:** Emmanuel Corels

This capstone lab combines every skill from **Stage 5 (Lessons 21–25)** into one realistic 4-node RouterOS v7.25.3 CHR topology:

- **Lesson 21 — IPv4 Addressing & ARP Hardening:** `bridge-lan` locked down with `arp=reply-only` + explicit static ARP for static servers.
- **Lesson 22 — DHCP Server, Static Leases & DHCP Relay:** `dhcp-office` with `add-arp=yes`, static reservation `10.50.10.10` for `office-lan`, and active `dhcp-relay` for `bridge-branch` (`10.50.30.1/24`).
- **Lesson 23 — RouterOS DNS & Split-Horizon DNS:** Local resolver (`allow-remote-requests=yes`) returning internal `10.50.10.50` for `portal.ecacorp.lab` while external ISP DNS returns public `203.0.113.2`.
- **Lesson 24 — Source NAT, Destination NAT, Hairpin NAT & CGNAT (RFC 6598):** Deterministic `src-nat` (`203.0.113.2`) on static WAN, port forward `203.0.113.2:8080 -> 10.50.10.50:80`, LAN Hairpin NAT fix, and carrier-grade RFC 6598 (`100.64.25.2 -> 198.51.100.25:20000-21999`) on `isp-edge`.

## Lab Architecture

```
          +----------------------------------------+
          |               isp-edge                 |  Upstream ISP & Carrier Edge
          |  bridge-ext: 198.51.100.80/32 (HTTP)   |  External DNS: portal.ecacorp.lab -> 203.0.113.2
          |              198.51.100.25/32 (CGNAT)  |  RFC 6598 Port Blocks: 20000-21999
          +----------------------------------------+
                | ether2 (203.0.113.1/30)        | ether3 (100.64.25.1/30)
                | Public Business WAN            | ISP CGNAT Uplink (RFC 6598)
                | ether2 (203.0.113.2/30)        | ether5 (100.64.25.2/30)
          +----------------------------------------+
          |              office-gw                 |  Small-Office Core Router
          |  bridge-lan (ether3+ether4):           |  arp=reply-only, DHCP add-arp=yes
          |    10.50.10.1/24 (DNS + NAT + Hairpin) |  Split-Horizon DNS: portal.ecacorp.lab -> 10.50.10.50
          |  bridge-branch: 10.50.30.1/24          |  DHCP Relay -> 10.50.10.50
          +----------------------------------------+
                 | ether3                    | ether4
                 |                           |
          +--------------+            +--------------+
          |  office-lan  |            |  app-server  |
          | 10.50.10.10  |            | 10.50.10.50  |
          | (DHCP Static)|            | (Static ARP, |
          |  DNS .10.1   |            |  HTTP :80)   |
          +--------------+            +--------------+
```

## Contents

- `stage05_ipv4_dhcp_dns_nat_cheatsheet.pdf` — Printable 1-page Stage 5 IPv4, DHCP, DNS & NAT Cheat Sheet
- `challenge/` — Broken 4-node configs with 5 realistic Stage 5 faults (`README.md` lists symptoms & troubleshooting goals)
- `solution/` — Complete verified working RouterOS v7 `.rsc` configs for all 4 nodes
- `verify_stage05.py` — Live 10-check automated verifier (run against both `challenge/` and `solution/`)

## Quick Start

```bash
# Run the 10-check automated verifier against your live 4-node CHR lab:
python3 verify_stage05.py
```
