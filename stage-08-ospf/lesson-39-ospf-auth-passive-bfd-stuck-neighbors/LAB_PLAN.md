# Lesson 39 — OSPF Auth, Passive Interfaces, BFD Failover & Fixing Stuck Neighbors

Platform: MikroTik CHR 7.25.3, 3 QEMU VMs, 256 MiB each. All router links are point-to-point in backbone area 0.0.0.0.

| Link | Side A | Side B |
|---|---|---|
| r1–r2 | r1 ether2 10.39.12.1/30 | r2 ether2 10.39.12.2/30 |
| r2–r3 | r2 ether3 10.39.23.1/30 | r3 ether2 10.39.23.2/30 |
| r1–r3 (direct) | r1 ether3 10.39.13.1/30 | r3 ether3 10.39.13.2/30 |

Loopbacks and router IDs: 10.255.39.1, 10.255.39.2, 10.255.39.3. r3 user LAN: lan0, 192.168.39.1/24.

SSH ports: 3131–3133. Serial ports: 4791–4793. UDP link ports: 30501–30506.

## Verified behavior
1. MTU mismatch: r3 ether3 at 1400, r1 ether3 at 1500. r1 stayed in Exchange and r3 in ExStart. r3 logged "dropping DD from - mtu size too large". Restoring 1500 returned the neighbor to Full.
2. Area mismatch: moving r2 ether3 to area 1 removed the r2–r3 adjacency. r3 briefly showed Init, then timed out. Moving r2 ether3 back to the backbone restored Full.
3. Passive: r3 lan0 changed from designated router to passive; r1 kept the route to 192.168.39.0/24.
4. Authentication: one-sided SHA-256 dropped the neighbor after the dead interval. Logs: "message has no authentication", "type mismatch", and "sha mismatch" for a wrong key.
5. Silent failure without BFD: firewall rules dropped traffic entering ether3 on r1 and r3. r1 declared the neighbor down by timeout after about 36 seconds and lost 70 pings sent every 500 ms.
6. Silent failure with BFD: min-tx=150ms, min-rx=150ms, multiplier=3, hold time 450 ms. r1 logged "bfd down" and lost 2 pings, switching to the path through r2.

Disabling r3 ether3 is not a silent failure: the other router learned an alternate route quickly even without BFD. Use the firewall test to demonstrate the difference.

The key Lab39-Key is a lab-only example. Router exports hide authentication keys; add auth-key to each authenticated template before importing an export.
