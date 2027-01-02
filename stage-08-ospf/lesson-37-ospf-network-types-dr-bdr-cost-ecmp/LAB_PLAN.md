# Lesson 37 — Lab & CLI Ground-Truth Plan (verified on the lab)

**Lesson:** 37 — OSPF Network Types, DR/BDR Election, Cost Tuning & ECMP (Stage 8, Dynamic Routing with OSPF v2 & v3)
**Platform:** MikroTik CHR 7.25.3, 3 QEMU VMs (max 3 CHR rule), 256 MiB each.
**Status:** Verified on the Lesson 37 lab. `ground_truth_outputs.txt` holds the captured output of every command, and the `.rsc` files are the verified `/export` of each router after the ECMP step.

## Topology — one broadcast segment (DR/BDR) + point-to-point triangle sides (cost / ECMP)

```
   r1 ether3 10.37.12.1/30 ===== ptp ===== 10.37.12.2/30 ether3 r2
        |                                                        |
        | ether2                                                 | ether2
        | 10.37.123.1/24                                         | 10.37.123.2/24
        +==================== [ broadcast segment ] =============+
        |              10.37.123.0/24   (QEMU UDP L2 hub)          |
        |                    10.37.123.3/24 ether2                |
        |                          [r3]                           |
   r1 ether4 10.37.13.1/30 ===== ptp ===== 10.37.13.2/30 ether3 r3
   r2 ether4 10.37.23.2/30 ===== ptp ===== 10.37.23.3/30 ether4 r3

   loopbacks (bridge "lo", router-ids): r1 10.255.37.1/32, r2 10.255.37.2/32, r3 10.255.37.3/32
```

Why this shape:
- The shared segment with **three** routers is a real multi-access broadcast network, so OSPF elects a DR and a BDR and the third router is DROther. (With only two routers one is DR and the other BDR, and priority 0 is harder to show.)
- The point-to-point sides give r1 two more paths toward r3's loopback: direct r1–r3, and r1–r2–r3. Together with the broadcast path this lets us steer the path with cost and then build equal-cost paths for ECMP.
- All links stay in backbone area 0.0.0.0 (multi-area is Lesson 38).

| Link | A side | B side | Ports |
|---|---|---|---|
| broadcast segment | r1 ether2, r2 ether2, r3 ether2 | L2 hub `l2hub37.py` | VM local 30381/30382/30383 -> hub 30384/30385/30386 |
| link12 (ptp) | r1 ether3 10.37.12.1/30 | r2 ether3 10.37.12.2/30 | UDP 30387 <-> 30388 |
| link13 (ptp) | r1 ether4 10.37.13.1/30 | r3 ether3 10.37.13.2/30 | UDP 30389 <-> 30390 |
| link23 (ptp) | r2 ether4 10.37.23.2/30 | r3 ether4 10.37.23.3/30 | UDP 30391 <-> 30392 |

Management (user net): r1 SSH 3111 / WWW 8421 / SSL 8431 / serial 4771; r2 3112/8422/8432/4772; r3 3113/8423/8433/4773.
MACs 52:54:00:37:0N:0M. Checked against L32–L36 ranges (SSH 3041–3103, serial 4701–4763, UDP 30201–30372).

**Broadcast segment wiring:** QEMU `socket` UDP links are point-to-point, so three routers cannot share one UDP pair. `l2hub37.py` is a tiny user-space Ethernet hub: it listens on 30384–30386 and forwards every frame received from one router to the other two (flooding, like a hub). No root, no bridge, no tap. It is started by `lablib37.boot_all()` and stopped by `kill_vms()`. Fallback if the hub misbehaves: QEMU multicast socket (`-netdev socket,mcast=230.0.37.1:30381`) — verify before use.

## RouterOS v7 knobs used (official manual, docs/ospf_manual.txt)
- Interface template `type=` : broadcast (default on Ethernet), ptp, nbma, ptmp (exact accepted values to verify with `type=` tab completion / error text).
- Interface template `priority=` : default 128 (manual example shows `priority=128`); 0 = never DR or BDR.
- Interface template `cost=` : manual says the default cost is **1** on every link speed ("The cost of an interface is 1 by default, on every link speed, so without changes OSPF counts hops"). Cost applies to traffic leaving the interface, so change it at both ends to steer both directions.
- Route metric: `/routing/route/print detail where dst-address=...` field `ospf.metric`.
- DR/BDR visible in `/routing/ospf/neighbor/print detail` (`dr=`, `bdr=`) and `/routing/ospf/interface/print detail` (`state=dr|bdr|dr-other|ptp`).
- Network LSA (type 2) is originated by the DR on a broadcast segment.

## Ground-truth sequence (run_gt37.py) — NOT RUN
| # | Step | Commands | Expected (verify) |
|---|---|---|---|
| 0 | Boot + baseline | boot_all (starts hub); `/system/resource/print`; `/ip/address/print`; `/interface/print` | 7.25.3; ether2 on segment, ether3/ether4 on ptp links, lo; no OSPF |
| 1 | Segment L2 check | r1 `/ping 10.37.123.2 count=2`, `/ping 10.37.123.3 count=2`; r2 `/ping 10.37.123.3` | replies (proves the hub floods between all three) |
| 2 | Build single-area OSPF (Lesson 36 recap) | each: instance ospf-v2 version=2 router-id=lo; area backbone 0.0.0.0; template `interfaces=ether2,ether3,ether4`; template `interfaces=lo passive` | — |
| 3 | Neighbors | `/routing/ospf/neighbor/print detail` on all | each router has neighbors on the segment + its ptp links, Full |
| 4 | DR/BDR default election | `/routing/ospf/interface/print detail` ; neighbor detail | on ether2: one DR, one BDR, one DROther; equal priority 128 so highest router-id wins (verify which) |
| 5 | Network LSA | `/routing/ospf/lsa/print where type=network` | one network LSA originated by the DR, id = DR interface address |
| 6 | PTP sides | interface detail for ether3/ether4 | state=ptp type=ptp when set type=ptp; if left default, Ethernet /30 may show DR/BDR (verify default) |
| 7 | Set ptp on the three sides | both ends: `/routing/ospf/interface-template/set [find interfaces=ether3] type=ptp` (and ether4) | state=ptp, no DR/BDR on those links |
| 8 | **Failure-first: network-type mismatch** | r1 ether4 stays/sets `type=ptp`, r3 ether3 set `type=broadcast` | adjacency stuck (Init/ExStart/2-Way — capture exact state) and r1 loses/keeps routes (capture); fix r3 back to ptp, Full returns |
| 9 | Priority change | r1: `set [find interfaces=ether2] priority=200`; r3: `... priority=0` | DR election is non-preemptive: record whether DR changes immediately or only after reset (verify) |
| 10 | Force re-election | disable/enable ether2 on the segment routers or restart OSPF instance (choose the method that works; record it) | r1 = DR (priority 200), BDR = r2, r3 = DROther (priority 0) |
| 11 | Default costs + routes | r1 `/ip/route/print detail where ospf and dst-address=10.255.37.3/32`; `/routing/route/print detail where dst-address=10.255.37.3/32` | which path r1 uses to r3 loopback and its ospf.metric |
| 12 | **Cost tuning** | raise cost on the currently used path at both ends (e.g. `cost=100`) | r1 route to 10.255.37.3/32 moves to another next hop; traceroute confirms |
| 13 | Restore costs | set costs back to default | original path returns |
| 14 | **ECMP** | set costs so two paths from r1 to 10.255.37.3/32 are equal (e.g. broadcast path cost and direct ptp path cost equal, third path higher) | `/ip/route/print detail` shows two gateways for 10.255.37.3/32 (ECMP flag — verify flag letter) |
| 15 | ECMP evidence | `/tool/traceroute` to r3 loopback; interface counters on ether2 vs ether4 during several pings from different sources if per-connection hashing is visible | record what is actually observable; do not claim per-packet balancing unless seen |
| 16 | Export | `/export file=<n>_lesson37`, `/file/print` | .rsc saved |

Record any convergence times used later in charts. Charts use only verified values or official manual values.

## Demo recording plan (after Lessons 35 and 36 release the VMs + recorder)
- s02 demo (plain terminal): failure-first network-type mismatch on the r1–r3 ptp link, stuck neighbor, fix.
- s04 demo (plain terminal): broadcast segment, neighbor/interface detail, DR/BDR, network LSA, priority 200 / priority 0, re-election. Pause & Predict before the re-election result.
- s05 demo (plain terminal): ptp type on the sides, cost tuning steers r1 -> r3 loopback, restore, ECMP with both next hops, traceroute.
- VS Code project view: repo lab scripts (`lablib37.py`, `l2hub37.py`, `run_gt37.py`) and the .rsc files shown in VS Code (file tree + code + integrated terminal), as in Lesson 36.
- 2–3 focus highlights per demo.
