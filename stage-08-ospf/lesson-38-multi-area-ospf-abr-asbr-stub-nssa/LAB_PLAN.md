# Lesson 38 — Lab & CLI Ground-Truth Plan (verified on the lab)

**Lesson:** 38 — Multi-Area OSPF: ABRs, ASBRs, Stub/NSSA Areas & Summarization (Stage 8, Dynamic Routing with OSPF v2 & v3)
**Platform:** MikroTik CHR 7.25.3, 3 QEMU VMs, 256 MiB each.

## Topology

```
 [r1] backbone, later ASBR       [r2] ABR                                  [r3] area 0.0.0.1
 ether2 10.38.12.1/30 ========== ether2 10.38.12.2/30
                                      ether3 10.38.23.1/30 ================ ether2 10.38.23.2/30
       backbone area 0.0.0.0                         area 0.0.0.1

 loopbacks (bridge "lo", router IDs): r1 10.255.38.1, r2 10.255.38.2, r3 10.255.38.3
 r3 area-1 LANs on bridges lan0..lan3: 10.38.1.1/24, 10.38.2.1/24, 10.38.3.1/24, 10.38.4.1/24
 r1 external statics (blackhole): 172.16.38.0/24, 172.16.39.0/24
 r3 NSSA external static (blackhole): 192.168.38.0/24
```

Router (type 1) and network (type 2) LSAs stay inside their area. The ABR advertises inter-area prefixes in type 3 LSAs. Every non-backbone area must connect to backbone area 0.0.0.0.

| Link | A side | B side | Local UDP ports |
|---|---|---|---|
| link12 (backbone) | r1 ether2 10.38.12.1/30 | r2 ether2 10.38.12.2/30 | 30401 and 30402 |
| link23 (area 1) | r2 ether3 10.38.23.1/30 | r3 ether2 10.38.23.2/30 | 30403 and 30404 |

Local SSH management ports: r1 3121, r2 3122, r3 3123.

## Test stages

1. **Multi-area, area 1 type=default.** Create OSPF instances and areas, point-to-point templates for the links, and passive templates for loopbacks and LANs. Neighbors reach Full, r2's router LSA shows the ABR bit, and type 3 inter-area-prefix LSAs carry routes between the areas.
2. **Summarization.** On r2: `/routing/ospf/area/range/add area=area1 prefix=10.38.0.0/22 advertise=yes`. The range covers 10.38.0.0–10.38.3.255, so r1 learns 10.38.0.0/22 plus the separate 10.38.4.0/24. With `advertise=no`, the covered networks are suppressed. Removing the range restores individual routes. Adding 10.38.0.0/24 itself to area 1 caused r1 to receive 10.38.0.0/24 instead of the summary in an earlier test.
3. **ASBR.** r1 adds two blackhole static routes and enables `redistribute=static`. r3 learns both networks through type 5 external LSAs, and r2 advertises the ASBR into area 1 with a type 4 inter-area-router LSA.
4. **Area-type mismatch.** Set only r2's area 1 to stub. The adjacency drops and the log reports a mismatch. Set r3 to the same type to restore it.
5. **Stub.** External type 5 LSAs are blocked in area 1, while inter-area summaries remain. `default-cost=10` on r2 injects a default route; unsetting it removes that route.
6. **Totally stubby.** Set `no-summaries` on r2. r3 keeps its intra-area routes and the default route.
7. **NSSA conversion.** `run_gt38.py` changes the existing area to NSSA. r3 originates a type 7 LSA for 192.168.38.0/24, but in this RouterOS 7.25.3 test r2 did not translate it after the conversion from stub.
8. **External type 2.** r1's output filter sets `ospf-ext-type type2` and `ospf-ext-metric 50`.

## Fresh NSSA demonstration

Start with fresh routers and create area 1 with `type=nssa` on both r2 and r3. Configure r1's external routes, then add r3's 192.168.38.0/24 and enable static redistribution on r3. r3 originates a type 7 LSA, r2 translates it into type 5, and r1 sees forwarding address 10.38.4.1 and metric 3. Setting `nssa-translator=no` on r2 withdraws the translated route; setting `nssa-translator=yes` restores it. See `ground_truth_fresh_nssa.txt`.
