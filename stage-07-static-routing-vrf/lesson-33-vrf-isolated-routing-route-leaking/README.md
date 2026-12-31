# Lesson 33 — VRF on RouterOS v7: Isolated Routing Tables, Route Leaking & Management VRF

**Stage 7 — Static Routing, VRF, Policy Routing & Multi-WAN Resilience**
**Course:** MikroTik CHR & RouterOS: From Basics to Advanced Networking (Emmanuel Corels Academy)

## 3-Node CHR 7.25.3 Lab Topology
- **`cust-a` (Tenant A):** `ether2 10.33.12.2/30`, `bridge-lan-a 192.168.100.1/24` (overlapping RFC1918 LAN), default route `10.33.12.1`
- **`pe-rtr` (Provider Edge / Core VRF Router):**
  - `ether2 10.33.12.1/30` -> `vrf-alpha`
  - `ether3 10.33.13.1/30` -> `vrf-beta`
  - `bridge-oob 10.33.250.1/24` -> `vrf-mgmt` (dedicated out-of-band management VRF)
  - `ether1` -> `main` (lab SSH management)
- **`cust-b` (Tenant B):** `ether2 10.33.13.2/30`, `bridge-lan-b 192.168.100.1/24` (identical overlapping LAN!), `bridge-shared 10.33.200.1/24` (shared partner service for controlled cross-VRF route leaking)

## Files
- `lablib33.py` — 3-node QEMU CHR 7.25.3 lab launcher & SSH/serial automation
- `run_gt33.py` — End-to-end live verification script (collision -> VRF isolation -> symmetric route leaking -> management VRF)
- `pe_rtr_lesson33.rsc` — Clean exported RouterOS 7.25.3 configuration from `pe-rtr`
- `ground_truth_outputs.txt` — Full captured live RouterOS 7.25.3 command outputs
- `Lesson_33_Cheat_Sheet.pdf` — 1-page printable RouterOS v7 VRF command & troubleshooting cheat sheet
