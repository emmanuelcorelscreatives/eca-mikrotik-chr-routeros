# Stage 5 Capstone Solution — Verified Small-Office & ISP Edge NAT Router Build

These four `.rsc` scripts represent the complete, verified Stage 5 solution:

- `isp_edge.rsc` — Public WAN `203.0.113.1/30`, external HTTP loopback `198.51.100.80/32`, external public DNS (`portal.ecacorp.lab -> 203.0.113.2`), and deterministic RFC 6598 CGNAT port-block NAT (`100.64.25.2 -> 198.51.100.25:20000-21999`).
- `office_gw.rsc` — Hardened `bridge-lan` (`arp=reply-only`), static ARP for `app-server`, `dhcp-office` with `add-arp=yes` and static lease `10.50.10.10`, active `relay-branch`, RouterOS DNS with split-horizon `portal.ecacorp.lab -> 10.50.10.50`, deterministic `src-nat` on `ether2`, `dst-nat` `203.0.113.2:8080 -> 10.50.10.50:80`, and `hairpin-nat-lan`.
- `office_lan.rsc` — DHCP client on `ether2` receiving static lease `10.50.10.10/24` and DNS `10.50.10.1`.
- `app_server.rsc` — Static server `10.50.10.50/24` serving HTTP on port `80`.

Verify with `python3 ../verify_stage05.py` (expected: **10/10 checks PASSED**).
