# MikroTik CHR & RouterOS: From Basics to Advanced Networking

> **Copy-Pasteable RouterOS v7 Commands & Line-by-Line Config Walkthrough:** Read [COMMANDS_AND_CODE_GUIDE.md](./COMMANDS_AND_CODE_GUIDE.md) for every exact RouterOS v7 command, `.rsc` configuration block, and line-by-line explanation across all published stages so you never have to retype configs from video.


Official hands-on lab repository for **MikroTik CHR & RouterOS: From Basics to Advanced Networking** by **Emmanuel Corels** (**Emmanuel Corels Academy**, www.emmanuelcorels.com).

> **Copy-Paste Command Reference:** Start here → **[COMMANDS_AND_EXPLANATIONS.md](COMMANDS_AND_EXPLANATIONS.md)** (and printable **[COMMANDS_AND_EXPLANATIONS.pdf](COMMANDS_AND_EXPLANATIONS.pdf)**) — verified RouterOS v7 commands and concise line-by-line *how-and-why* explanations for **Lessons 1–31**.

## Course Structure

- **Stage 1 — Networking Fundamentals & MikroTik Ecosystem** (`stage-01-foundations/`)
  - `stage01_networking_foundations_cheatsheet.pdf` — Printable 1-page Stage 1 Quick Reference Cheat Sheet
  - `challenge/` — Stage 1 Finale Mini-Challenge: Diagnose & right-size a failing 3-site MikroTik RB/CRS/CCR/CHR deployment
  - `solution/` — Verified reference solution and automated pass/fail verification script

- **Stage 2 — Deploying CHR & RouterOS v7 Administration** (`stage-02-chr-admin/`)
  - `stage02_chr_admin_cheatsheet.pdf` — Printable 1-page Stage 2 Administration Cheat Sheet
  - `challenge/` — Stage 2 Capstone Mini-Challenge: Harden an unhardened RouterOS v7 CHR baseline
  - `solution/` — Hardened RouterOS v7 `.rsc` solution and `verify_stage02.py` automated verifier

- **Stage 3 — Layer 2 Switching, Resilience & Campus Security** (`stage-03-l2-switching/`)
  - `stage03_l2_switching_cheatsheet.pdf` — Printable 1-page Stage 3 Layer 2 & Campus Core Cheat Sheet
  - `challenge/` — Stage 3 Capstone Mini-Challenge: Repair a broken 3-switch campus (`core-1`, `core-2`, `acc-1`) with hijacked RSTP root, blocked inter-core links, and open access ports
  - `solution/` — Resilient Campus Core `.rsc` configs (`bond-core` 802.3ad LACP, deterministic RSTP root hierarchy, DHCP/IGMP Snooping, `horizon=1`, `bpdu-guard=yes`) and live 8-check verifier `verify_stage03.py`

- **Stage 4 — 802.1Q VLANs, Inter-VLAN Routing & Wireless (CAPsMAN)** (`stage-04-vlans-wifi/`)
  - `stage04_vlans_wifi_cheatsheet.pdf` — Printable 1-page Stage 4 VLANs, Inter-VLAN Firewall & CAPsMAN v7 Cheat Sheet
  - `challenge/` — Stage 4 Capstone Mini-Challenge: Rescue a broken 3-node multi-VLAN campus (`campus-gw`, `campus-sw`, `campus-clients`) with missing IoT trunk VLAN, unhardened switchports, wide-open inter-VLAN routing, and exposed CAPsMAN
  - `solution/` — Hardened 4-VLAN campus `.rsc` configs (802.1Q access/trunk/AP hybrid, DHCP, NAT, stateful L3 firewall isolation, 5 modular `wifi-qcom` layers + CAPsMAN v7 locked to `vlan99-mgmt` with auto TLS certs)
  - `verify_stage04.py` — Live 10-check automated campus verifier

- **Stage 5 — IPv4, DHCP, DNS & NAT (Complete Small-Office & ISP Edge Build)** (`stage-05-ipv4-dhcp-dns-nat/`)
  - `stage05_ipv4_dhcp_dns_nat_cheatsheet.pdf` — Printable 1-page Stage 5 IPv4, DHCP, DNS & NAT Cheat Sheet
  - `challenge/` — Stage 5 Capstone Mini-Challenge: Rescue a broken 4-node small-office & ISP edge lab (`isp-edge`, `office-gw`, `office-lan`, `app-server`) with broken `arp=reply-only`, missing DHCP `add-arp=yes` & relay, disabled DNS/split-horizon, broken Source/Destination/Hairpin NAT, and missing RFC 6598 CGNAT port blocks
  - `solution/` — Complete verified RouterOS v7 `.rsc` configs combining ARP hardening, DHCP + Relay, Split-Horizon DNS, deterministic `src-nat`, `dst-nat`, Hairpin NAT, and RFC 6598 CGNAT port blocks (`20000-21999`)
  - `verify_stage05.py` — Live 10-check automated Stage 5 verifier

- **Stage 6 — Stateful Firewall, Threat Defense & Device Hardening** (`stage-06-stateful-firewall/`)
  - `lesson-26-packet-flow-conntrack/` — Lesson 26 3-node CHR 7.25.3 lab (`lan-client`, `edge-fw`, `wan-host`): failure-first `input` vs `forward` proof, live conntrack 5-tuple & flags, 4-rule stateful forward policy, FastTrack bypass, and Raw table `notrack` (`edge_fw_lesson26.rsc`, `lablib26.py`, `run_gt26.py`)
  - `lesson-27-input-forward-address-lists/` — Lesson 27 3-node CHR 7.25.3 lab: production `input` & `forward` chains, interface lists, `MGMT-ADMINS` & `BLOCKED-HOSTS` address lists, and dynamic temporary access
  - `lesson-28-port-knocking-dynamic-address-lists/` — Lesson 28 3-node CHR 7.25.3 lab: 3-stage SSH brute-force trap (`SSH-BLACKLIST`) and stealth 3-port knocking (`4101 -> 7202 -> 9303`)
  - `lesson-29-raw-table-bogons-ddos-defense/` — Lesson 29 3-node CHR 7.25.3 lab: `/ip/firewall/raw` pre-conntrack defense, 11-prefix WAN `BOGONS`, `notrack`, kernel SYN cookies, `SYN-FLOOD` jump chain, `connection-limit`, and TCP `tarpit` (`edge_fw_lesson29.rsc`, `lablib29.py`, `run_gt29.py`)

  - `lesson-30-device-hardening-ssh-pki-romon/` — **Stage 6 Finale** 3-node CHR 7.25.3 lab: services & L2 lockdown, `netops-ro` & `ed25519` SSH + `strong-crypto`, local EC `secp384r1` PKI/TLS 1.2, RoMON out-of-band overlay, and unified L26–L30 firewall (`edge_fw_lesson30.rsc`, `mgmt_jump_lesson30.rsc`, `lablib30.py`, `run_gt30.py`)
  - `challenge/` & `solution/` — Stage 6 Finale hands-on hardening challenge and worked solution
  - `stage06_firewall_hardening_cheatsheet.pdf` — 1-page Stage 6 Firewall & Hardening quick-reference PDF

- **Stage 7 — Static Routing, VRF, Policy Routing & Multi-WAN Resilience** (`stage-07-static-routing-vrf/`)
  - `lesson-31-routing-table-distance-scope-ecmp/` — **Stage 7 opener** 3-node CHR 7.25.3 lab (`gw-a`, `core-rtr`, `gw-b`): failure-first `no route`, connected/static/blackhole routes and flags, administrative distance with a floating backup and failover, recursive next hops with `scope` and `target-scope`, and ECMP (`A s +`) across both gateways (`core_rtr_lesson31.rsc`, `lablib31.py`, `run_gt31.py`)

  - `lesson-32-routing-tables-rules-pbr/` — Lesson 32 3-node CHR 7.25.3 lab (`gw-a`, `core-rtr`, `gw-b`): RouterOS v7 `/routing/table` `fib` flag, source-based `/routing/rule` PBR, internal-subnet rule-order fix, `lookup` vs `lookup-only-in-table` failover/isolation, 2-step `/ip/firewall/mangle` PBR, and FastTrack `connection-mark=no-mark` guard (`core_rtr_lesson32.rsc`, `lablib32.py`, `run_gt32.py`)

  - `lesson-33-vrf-isolated-routing-route-leaking/` — Lesson 33 3-node CHR 7.25.3 lab (`cust-a`, `pe-rtr`, `cust-b`): overlapping `192.168.100.0/24` ECMP collision in `main`, `/ip/vrf/add` auto-FIB tables, `@vrf` gateway resolution, symmetric cross-VRF route leaking (`10.33.200.0/24`), and dedicated `vrf-mgmt` + `/ip/service` VRF audit (`pe_rtr_lesson33.rsc`, `lablib33.py`, `run_gt33.py`, `Lesson_33_Cheat_Sheet.pdf`)

  - `lesson-34-dual-wan-failover-recursive-netwatch/` — Lesson 34 3-node CHR 7.25.3 lab (`isp-a`, `edge-rtr`, `isp-b`): failure-first naive `check-gateway=ping` upstream brownout trap, script-free recursive failover (`scope=10`, `target-scope=11`), RouterOS v7 Netwatch `type=icmp` with `thr-loss-percent=85%`, custom up/down scripts, and `distance=254` blackhole anti-leak guard (`edge_rtr_lesson34.rsc`, `lablib34.py`, `run_gt34.py`, `Lesson_34_Cheat_Sheet.pdf`)
- `stage-07-static-routing-vrf/lesson-35-pcc-load-balancing-failover/` — Lesson 35 (Stage 7 Finale): PCC Load Balancing & Failover (`edge_rtr_lesson35.rsc`, `lablib35.py`, `run_gt35.py`, `Lesson_35_Cheat_Sheet.pdf`)
- `stage-07-static-routing-vrf/challenge/` & `solution/` — Stage 7 Finale Challenge (broken multi-WAN PCC router) + verified solution
- `stage-07-static-routing-vrf/stage07_static_routing_vrf_pcc_cheatsheet.pdf` — 1-page Stage 7 Quick-Reference Cheat Sheet PDF

*(Additional lessons and stages are added serially as the course progresses.)*
