# Stage 4 Capstone Solution — Segmented Corporate, Guest & IoT Campus

**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

## Included Reference Configs
- `campus_gw.rsc` — Core RouterOS 7.25.3 gateway: 4-VLAN `br-campus`, SVIs, DHCP servers, NAT masquerade, stateful L3 `input`/`forward` firewall isolation, 5 modular `wifi-qcom` profile layers, and CAPsMAN v7 locked to `vlan99-mgmt` with automatic TLS certificates.
- `campus_sw.rsc` — Hardened 802.1Q distribution/access switch: strict `admit-only-vlan-tagged` trunk (`ether2`), `admit-only-untagged-and-priority-tagged` access ports (`ether3/4/5`), AP hybrid port (`ether6`, PVID 99 + tagged `10,20,30`), and `vlan99-mgmt` SVI (`10.99.99.2/24`).
- `campus_clients.rsc` — Multi-VRF endpoint simulator (`vrf-corp`, `vrf-guest`, `vrf-iot`) for live DHCP & inter-VLAN isolation testing.

## Verification
```bash
python3 ../verify_stage04.py
```
Expected result: **`RESULT: 10/10 checks passed.`**
