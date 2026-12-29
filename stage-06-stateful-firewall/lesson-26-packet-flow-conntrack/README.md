# Lesson 26: RouterOS Packet Flow & Stateful Connection Tracking Deep Dive

Stage 6 opener for **MikroTik CHR & RouterOS: From Basics to Advanced Networking** by **Emmanuel Corels** (**Emmanuel Corels Academy**).

## 3-Node CHR 7.25.3 Lab Topology

| Node | Role | Interfaces & Addressing |
|---|---|---|
| `lan-client` | Internal LAN Host | `ether2`: `10.60.10.10/24`, gateway `10.60.10.1` |
| `edge-fw` | Stateful Perimeter Firewall | `ether3` (LAN): `10.60.10.1/24`, `ether2` (WAN): `203.0.113.2/30` |
| `wan-host` | External Web/DNS Server | `ether2`: `203.0.113.1/30`, `bridge-ext`: `198.51.100.80/32` |

## What You Prove Live
1. **Failure-First (`input` vs `forward`):** Adding `chain=input dst-address=198.51.100.80 action=drop` matches **0 packets** for transit traffic because RouterOS's routing decision sends non-local destinations down `forward`, not `input`.
2. **Conntrack 5-Tuple & Flags:** Inspecting `/ip/firewall/connection/tracking/print` and `/ip/firewall/connection/print detail` across live TCP (HTTP), UDP (DNS), and ICMP sessions (`S` seen-reply, `A` assured, `C` confirmed, `F` FastTrack, `s` srcnat, `reply-dst-address` showing the post-NAT WAN IP).
3. **4-Rule Stateful Forward Policy:** Accepting `established,related,untracked`, dropping `invalid`, allowing `new` from `in-interface-list=LAN`, and default-dropping all unsolicited WAN traffic.
4. **FastTrack & Raw `notrack`:** Verifying the `F` flag and dummy passthrough counters, plus bypassing conntrack RAM completely with `/ip/firewall/raw` `action=notrack`.

## Files
- `edge_fw_lesson26.rsc` — Clean RouterOS v7 configuration for `edge-fw`
- `lablib26.py` & `run_gt26.py` — Automated 3-node QEMU/KVM CHR lab runner & ground-truth verifier
