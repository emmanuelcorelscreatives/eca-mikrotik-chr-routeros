# Stage 4 Finale — Segmented Corporate, Guest & IoT Campus Network

**Course:** MikroTik CHR & RouterOS: From Basics to Advanced Networking
**Instructor:** Emmanuel Corels (**Emmanuel Corels Academy**, www.emmanuelcorels.com)
**Target Version:** RouterOS v7.25.3 CHR (3-node QEMU lab: `campus-gw`, `campus-sw`, `campus-clients`)

## Campus Architecture

```
              [ QEMU NAT Uplink / Internet (10.0.2.2) ]
                                 | ether1 (WAN)
                      +---------------------+
                      |      campus-gw      |  Core Router + DHCP + NAT
                      |  L3 Firewall +      |  CAPsMAN v7 (vlan99-mgmt, TLS auto)
                      |  br-campus (802.1Q) |
                      +---------------------+
                                 | ether2 (802.1Q Trunk: Tagged 10, 20, 30, 99)
                      +---------------------+
                      |      campus-sw      |  Access & Distribution Switch
                      |  br-sw (vlan-filt)  |  Mgmt SVI: 10.99.99.2/24 (VLAN 99)
                      +---------------------+
                       |     |     |      |
           ether3 (10) |     |     |      +--- ether6: AP Hybrid Port
         ether4 (20) --+     |     |                   (PVID 99 + Tagged 10,20,30)
           ether5 (30) ------+     |
                      +---------------------+
                      |   campus-clients    |  3-VRF Endpoint Simulator
                      |  vrf-corp  (ether2) |  -> 10.10.10.x/24 (DHCP)
                      |  vrf-guest (ether3) |  -> 10.20.20.x/24 (DHCP)
                      |  vrf-iot   (ether4) |  -> 10.30.30.x/24 (DHCP)
                      +---------------------+
```

## VLAN & IP Matrix

| VLAN ID | Name | Subnet | Gateway | DHCP Pool | Wi-Fi SSID | Policy |
|---|---|---|---|---|---|---|
| **10** | `vlan10-corp` | `10.10.10.0/24` | `10.10.10.1` | `.100-.199` | `ECA-Corp` (WPA2/WPA3 + 802.11r FT) | Internet allowed; protected from Guest/IoT |
| **20** | `vlan20-guest` | `10.20.20.0/24` | `10.20.20.1` | `.100-.199` | `ECA-Guest` (`client-isolation=yes`) | Internet only; blocked from Corp, IoT & Mgmt |
| **30** | `vlan30-iot` | `10.30.30.0/24` | `10.30.30.1` | `.100-.199` | `ECA-IoT` (`client-isolation=yes`) | Internet only; blocked from Corp, Guest & Mgmt |
| **99** | `vlan99-mgmt` | `10.99.99.0/24` | `10.99.99.1` | Static (`.2` switch) | *(Control Plane Only)* | Switch Mgmt & CAPsMAN v7 (UDP 5246/5247 + TLS) |

> **Honest CHR Note:** Virtual MikroTik CHR has **zero physical Wi-Fi radios** (`/interface/wifi/print` is empty). The native RouterOS v7 CAPsMAN controller, modular `wifi-qcom` profiles, and automatic TLS certificates configured here are 100% real and ready to provision physical `cAP ax` / `hAP ax2` access points over VLAN 99.

## Folder Contents

- `challenge/` — Starter broken campus configs (`broken_campus_gw.rsc`, `broken_campus_sw.rsc`, `broken_campus_clients.rsc`) and challenge brief
- `solution/` — Hardened reference solution configs (`campus_gw.rsc`, `campus_sw.rsc`, `campus_clients.rsc`)
- `verify_stage04.py` — Automated 10-check live lab verifier (SSH ports `2401`/`2402`/`2403`)
- `stage04_vlans_wifi_cheatsheet.pdf` — Printable 1-page Stage 4 Quick Reference Cheat Sheet

## Quick Verification

```bash
python3 verify_stage04.py
# Expected: RESULT: 10/10 checks passed.
```
