# Stage 4 Capstone Challenge — Rescue the Broken Multi-VLAN Campus

**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## The Broken Baseline
Load `broken_campus_gw.rsc`, `broken_campus_sw.rsc`, and `broken_campus_clients.rsc` onto your 3-node RouterOS 7.25.3 CHR lab. Four real-world Stage 4 faults are active right now:

1. **Missing Trunk VLAN 30:** `campus-sw` forgot `vlan-ids=30` on its bridge VLAN table, leaving IoT (`ether4` on `campus-clients`) stuck in `searching...` with zero DHCP lease.
2. **Unhardened Switchports:** Access ports `ether3/4/5` and trunk `ether2` accept arbitrary frames (`frame-types=admit-all`, `ingress-filtering=no`), and AP hybrid port `ether6` is missing tagged VLANs `10, 20, 30`.
3. **Zero Layer 3 Isolation:** Guest (`10.20.20.199`) can freely ping both Corporate (`10.10.10.199`) and Switch Management (`10.99.99.2`) with `0% packet loss`.
4. **Wide-Open CAPsMAN:** `/interface/wifi/capsman` is listening on `interfaces=all` without explicit `vlan99-mgmt` binding or modular multi-SSID profiles.

## Your 5 Objectives
1. Harden `campus-sw` ports (`ether2` tagged-only, `ether3/4/5` untagged-only with `ingress-filtering=yes`, `ether6` hybrid PVID 99 + tagged `10,20,30`) and add VLAN 30 to the trunk so IoT receives a `10.30.30.x` DHCP lease.
2. Create interface lists (`WAN`, `MGMT`, `CORP`, `UNTRUSTED`, `ALL-VLANS`) on `campus-gw`.
3. Build stateful `input` and `forward` firewall rules blocking Guest/IoT -> Corp, Guest/IoT -> Mgmt, and Guest <-> IoT while allowing internet egress (`10.0.2.2`).
4. Configure all 5 modular RouterOS v7 Wi-Fi profile layers (`security`, `channel`, `datapath` with `client-isolation=yes` on Guest/IoT, `configuration` for `ECA-Corp`/`ECA-Guest`/`ECA-IoT`, `provisioning`) and lock CAPsMAN strictly to `interfaces=vlan99-mgmt` with `ca-certificate=auto` and `certificate=auto`.
5. Run `python3 ../verify_stage04.py` and achieve **10/10 PASS**.
