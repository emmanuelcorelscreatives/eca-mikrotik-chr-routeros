# Lesson 36 — Lab & CLI Ground-Truth Plan (PRE-PRODUCTION, not yet run)

**Lesson:** 36 — Single-Area OSPF v2 in RouterOS v7: Instances, Areas & Templates (Stage 8, Dynamic Routing with OSPF v2 & v3)
**Platform:** MikroTik CHR 7.25.3, 3 QEMU VMs (max 3 CHR rule), 256 MiB each.
**Status:** Plan only. VMs NOT booted — Lesson 35 still owns the lab VMs / recorder. Every output below is an EXPECTATION to be confirmed by `run_gt36.py`; narration lines that quote outputs must be reconciled against `ground_truth_outputs.txt` before assembly.

## Topology — triangle, all links in backbone area 0.0.0.0

```
                 [r1]  lo 10.255.36.1/32   LAN ether4 192.168.36.1/24
            ether2 /        \ ether3
     10.36.12.1/30            10.36.13.1/30
              |                    |
     10.36.12.2/30            10.36.13.2/30
        ether2                  ether2
          [r2] ---------------- [r3]
        ether3   10.36.23.0/30   ether3
     10.36.23.1/30            10.36.23.2/30
   lo 10.255.36.2/32        lo 10.255.36.3/32
   LAN ether4 192.168.37.1/24   LAN ether4 192.168.38.1/24
```

Why a triangle: every router has two neighbors, so the link-state database has three router-LSAs and the
single-area SPF result is visible; cutting the direct r1–r3 link shows OSPF re-route via r2 (dynamic routing
vs the static routes of Stage 7) without touching Lesson 37 topics (DR/BDR, cost, ECMP) beyond a mention.

| Link | A side | B side | QEMU UDP ports |
|---|---|---|---|
| link12 | r1 ether2 10.36.12.1/30 | r2 ether2 10.36.12.2/30 | 30361 <-> 30362 |
| link13 | r1 ether3 10.36.13.1/30 | r3 ether2 10.36.13.2/30 | 30363 <-> 30364 |
| link23 | r2 ether3 10.36.23.1/30 | r3 ether3 10.36.23.2/30 | 30365 <-> 30366 |

Management (user net): r1 SSH 3101 / WWW 8361 / SSL 8401 / serial 4761; r2 3102/8362/8402/4762; r3 3103/8363/8403/4763.
MACs 52:54:00:36:0N:0M. Checked against L33–L35 port ranges (3071–3093, 30331–30356).

Loopback: `/interface/bridge/add name=lo` (no ports) — stable Router ID source, per MikroTik docs.

## RouterOS v7 OSPF building blocks (official manual, docs/ospf_manual.txt)
1. `/routing/ospf/instance` — version=2, router-id, redistribute, originate-default.
2. `/routing/ospf/area` — belongs to an instance; area-id 0.0.0.0 = backbone.
3. `/routing/ospf/interface-template` — selects interfaces by name (`interfaces=`) or network (`networks=`), puts them in an area; sets type, cost, timers, passive.
4. Dynamic results: `/routing/ospf/interface`, `/routing/ospf/neighbor`, `/routing/ospf/lsa`, `/ip/route print where ospf`.

## Ground-truth sequence (run_gt36.py)
| # | Step | Commands | Expected (verify) |
|---|---|---|---|
| 0 | Version + baseline | `/system/resource/print`; `/ip/address/print` on each | 7.25.3; link + lo + LAN addresses; no OSPF config |
| 1 | Before: reachability | r1 `/ping 192.168.38.1 count=3`; `/ip/route/print` | fails (no route) — static-route burden recap |
| 2 | Failure-first: v6 habit | r1 `/routing/ospf/network/add network=10.36.12.0/30 area=backbone` | error: no such command/menu in v7 (capture exact text) |
| 3 | Failure-first: template before area | r1 `/routing/ospf/interface-template/add area=backbone interfaces=ether2` | error: area does not exist (capture exact text) |
| 4 | r1 instance | `/routing/ospf/instance/add name=ospf-v2 version=2 router-id=10.255.36.1`; `/routing/ospf/instance/print detail` | instance listed |
| 5 | r1 area | `/routing/ospf/area/add name=backbone area-id=0.0.0.0 instance=ospf-v2`; print | backbone area |
| 6 | r1 templates | `.../interface-template/add area=backbone interfaces=ether2,ether3`; `... add area=backbone interfaces=lo,ether4 passive` | templates; dynamic interfaces appear |
| 7 | r1 alone | `/routing/ospf/interface/print`; `/routing/ospf/neighbor/print` | interfaces up, no neighbors yet |
| 8 | r2 + r3 same 3 steps (router-ids .2/.3) | as above | — |
| 9 | Neighbors | `/routing/ospf/neighbor/print` on all | 2 neighbors each, state Full |
| 10 | Interfaces | `/routing/ospf/interface/print detail` | state, type, cost=10? (v7 default cost; verify), hello 10s, dead 40s |
| 11 | LSDB | `/routing/ospf/lsa/print` | router LSAs from 10.255.36.1/.2/.3 (+ network LSAs if broadcast) |
| 12 | Routes | `/ip/route/print where ospf` on r1 | DAo routes to 10.36.23.0/30, 10.255.36.2/32, .3/32, 192.168.37.0/24, 192.168.38.0/24, distance 110 |
| 13 | End-to-end | r1 `/ping 192.168.38.1 src-address=192.168.36.1 count=3`; `/tool/traceroute 10.255.36.3` | 0% loss, direct via 10.36.13.2 |
| 14 | Pause & predict → link cut | r1 `/interface/ethernet/disable ether3`; wait dead interval; neighbor/route print; traceroute | r1–r3 adjacency drops; 192.168.38.0/24 via r2 (10.36.12.2); restore ether3, route returns |
| 15 | Template by network | on r3 replace interface-name template with `networks=10.36.23.0/30` variant (verify syntax) | same adjacency |
| 16 | Export | `/export file=r1_lesson36` etc., `/file/print` | .rsc files saved |

Record the wall-clock convergence time of step 14 (used for any chart). Charts in the lesson use only verified values.

## Demo recording plan (after Lesson 35 releases VMs + Xvfb)
- s02 demo (plain terminal, router CLI): baseline, v6 command failure, template-before-area failure, fix.
- s04 demo (plain terminal): r1 instance/area/templates line by line, r2/r3, neighbor/interface/LSA/route checks, ping. Ends with Pause & Predict.
- s05 demo: link cut + reconvergence + restore; template by networks; export.
- VS Code project view: the repo lab scripts (`lablib36.py`, `run_gt36.py`) and the three .rsc files are shown in VS Code (file tree + code + integrated terminal) in a short segment — e.g. opening of s05 export or a dedicated beat — while router CLI stays in the plain terminal.
