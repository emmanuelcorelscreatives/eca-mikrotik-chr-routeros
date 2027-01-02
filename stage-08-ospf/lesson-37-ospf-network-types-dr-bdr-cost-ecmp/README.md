# Lesson 37 — OSPF Network Types, DR/BDR Election, Cost Tuning & ECMP

**Stage 8:** Dynamic Routing with OSPF v2 & v3  
**Platform:** MikroTik CHR 7.25.3 (3-node QEMU lab: `r1`, `r2`, `r3`)  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

The `.rsc` files are the verified `/export` of each router at the end of the lesson (ECMP state). `ground_truth_outputs.txt` is the captured output of the full test sequence.

## Lab Topology

- Broadcast segment 10.37.123.0/24: r1 ether2 .1, r2 ether2 .2, r3 ether2 .3 (joined by `l2hub37.py`).
- Point-to-point r1 ether3 10.37.12.1/30 to r2 ether3 10.37.12.2/30.
- Point-to-point r1 ether4 10.37.13.1/30 to r3 ether3 10.37.13.2/30.
- Point-to-point r2 ether4 10.37.23.2/30 to r3 ether4 10.37.23.3/30.
- Loopbacks and router IDs: r1 10.255.37.1, r2 10.255.37.2, r3 10.255.37.3. All links are in backbone area 0.0.0.0.

## What You Build
1. **Baseline OSPF** with one interface template per interface, so `[find interfaces=ether3]` selects exactly that interface.
2. **Point-to-point network type** on both ends of the links between router pairs.
3. **Failure first:** a network-type mismatch on the r1-r3 link. The neighbor still reaches Full, but OSPF stops using the link. Matching both ends restores the direct route.
4. **DR/BDR election** on the broadcast segment, priority 200 on r1 and priority 0 on r3, and a re-election after bouncing ether2.
5. **Cost tuning:** segment cost 100 steers r1 to the r3 loopback over the direct link only.
6. **ECMP:** equal total costs give 10.255.37.3/32 two next hops on r1, and the reverse on r3.

## Files
- `lablib37.py` — boots and wires the routers; `python3 lablib37.py --status` checks the running routers and their OSPF state.
- `l2hub37.py` — user-space L2 hub that joins ether2 of all three routers into one broadcast segment.
- `run_gt37.py` — runs every command in the lesson and records the output.
- `r1_lesson37.rsc`, `r2_lesson37.rsc`, `r3_lesson37.rsc` — verified router exports.
- `Lesson_37_Cheat_Sheet.pdf` — one-page command cheat sheet.
