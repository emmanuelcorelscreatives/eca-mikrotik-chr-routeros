# Stage 1 Finale Mini-Challenge: Fix the Failing 3-Site MikroTik Architecture

## Scenario
A growing company rolled out a 3-site MikroTik deployment defined in `broken_topology.json`, and users are reporting severe slowdowns at **Site A** and **Site B**:

1. **Site-A-HQ-Core:** Needs **1.8 Gbps** of stateful NAT, firewalling, and 120 WireGuard tunnels (plus 10 Gbps local L2). Currently running a `CRS326-24G-2S+`.
2. **Site-B-Cloud-VPN:** Needs **850 Mbps** of cloud site-to-site WireGuard + BGP traffic. Currently running MikroTik `CHR` on a **Free** license.
3. **Site-C-Access-Floor:** Needs **14 Gbps** of local 24-port Layer 2 VLAN switching (0 Mbps L3 routing). Currently running a `CRS326-24G-2S+`.

## Your Mission
1. Run the platform auditor against the broken topology:
   ```bash
   python3 platform_audit_lab.py --config broken_topology.json
   ```
2. Identify **why** Site A and Site B fail (and why Site C passes!).
3. Edit a copy of `broken_topology.json` to select the right-sized MikroTik hardware family and CHR license tier without overspending.
4. Re-run `platform_audit_lab.py` until all 3 sites return `[PASS]` with exit code `0`.
5. Compare your design with `../solution/`.
