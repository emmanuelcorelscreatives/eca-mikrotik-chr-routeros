# Stage 5 Capstone Mini-Challenge — Rescue the Broken Small-Office & ISP Edge Router

**Scenario:** A junior engineer migrated the small-office core router (`office-gw`) and ISP carrier edge (`isp-edge`) to RouterOS v7, and now almost nothing works:

1. **ARP / L2 Blackhole (L21):** `office-gw` cannot ping `app-server` (`10.50.10.50`), and `office-lan` struggles on the `arp=reply-only` bridge.
2. **DHCP & Relay Broken (L22):** `dhcp-office` is not injecting dynamic ARP entries, and `relay-branch` for `bridge-branch` (`10.50.30.1/24`) is disabled.
3. **DNS & Split-Horizon Dead (L23):** `office-lan` cannot resolve `ext.ecacorp.lab` or `portal.ecacorp.lab` through `10.50.10.1`.
4. **Outbound NAT, Port Forward & Hairpin NAT Broken (L24):** Outbound HTTP from `office-lan` fails, external access to `http://203.0.113.2:8080/` fails, and internal Hairpin access to `http://203.0.113.2:8080/` fails.
5. **CGNAT RFC 6598 Missing (L24):** `isp-edge` has no deterministic port-block NAT (`20000-21999`) for subscriber `100.64.25.2`.

## Your Mission

Import the four `broken_*.rsc` configs, diagnose every fault using RouterOS CLI (`/interface/bridge/print`, `/ip/arp/print`, `/ip/dhcp-server/print`, `/ip/dns/print`, `/ip/firewall/nat/print`), repair all five faults, and prove a **10/10 PASS** with:

```bash
python3 ../verify_stage05.py
```
