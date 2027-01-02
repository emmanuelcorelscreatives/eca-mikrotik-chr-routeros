# Lesson 38 — Multi-Area OSPF: ABRs, ASBRs, Stub/NSSA Areas & Summarization

**Stage 8:** Dynamic Routing with OSPF v2 & v3  
**Platform:** MikroTik CHR 7.25.3 (3-node QEMU lab: `r1`, `r2`, `r3`)  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

The `.rsc` files are the verified `/export` of each router in the final fresh-NSSA demonstration. `ground_truth_outputs.txt` contains the main test sequence, and `ground_truth_fresh_nssa.txt` contains the separate fresh-NSSA verification.

## Lab Topology

- Backbone area 0.0.0.0: r1 ether2 10.38.12.1/30 to r2 ether2 10.38.12.2/30.
- Area 0.0.0.1: r2 ether3 10.38.23.1/30 to r3 ether2 10.38.23.2/30.
- Loopbacks and router IDs: r1 10.255.38.1, r2 10.255.38.2, r3 10.255.38.3.
- r3 LAN bridges lan0–lan3: 10.38.1.1/24, 10.38.2.1/24, 10.38.3.1/24 and 10.38.4.1/24.

## What You Build

1. **Multi-area OSPF:** r2 is the area border router (ABR) connecting the backbone to area 1.
2. **Summarization:** 10.38.0.0/22 covers r3's first three LANs; 10.38.4.0/24 remains a separate route. Test `advertise=yes`, `advertise=no`, and removal of the range.
3. **External routes:** r1 redistributes blackhole static routes as an autonomous system boundary router (ASBR), then changes their external type and metric with an output filter.
4. **Stub and totally stubby areas:** cause an area-type mismatch, fix it, and compare the routing tables and default routes.
5. **NSSA:** on a fresh lab, create area 1 as an NSSA. r3 injects 192.168.38.0/24 as a type 7 LSA, and r2 translates it into a type 5 LSA. Disable and re-enable translation to compare the results.

On RouterOS 7.25.3 in this lab, converting the existing stub area to an NSSA did not translate r3's type 7 LSA. Create the NSSA from the beginning to reproduce successful translation.

## Commands

See the [complete commands and explanations](../../COMMANDS_AND_EXPLANATIONS.md).

## Files

- `lablib38.py` — boots and wires the routers; `python3 lablib38.py --status` checks the running routers.
- `run_gt38.py` — runs the main test sequence on a fresh boot and turns the routers off when finished.
- `LAB_PLAN.md` — topology and expected results.
- `r1_lesson38.rsc`, `r2_lesson38.rsc`, `r3_lesson38.rsc` — verified router exports from the fresh-NSSA demonstration.
- `Lesson_38_Cheat_Sheet.pdf` — one-page command cheat sheet.

```bash
python3 run_gt38.py
# While the routers are running:
python3 lablib38.py --status
```
