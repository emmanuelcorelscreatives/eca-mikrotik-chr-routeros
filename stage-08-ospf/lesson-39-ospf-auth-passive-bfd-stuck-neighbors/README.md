# Lesson 39 — OSPF Auth, Passive Interfaces, BFD Failover & Fixing Stuck Neighbors

**Stage 8:** Dynamic Routing with OSPF v2 & v3  
**Platform:** MikroTik CHR 7.25.3 (3-node QEMU lab: r1, r2, r3)  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

The lab is a triangle of point-to-point links in backbone area 0.0.0.0. See LAB_PLAN.md for addressing and verified results.

## What You Build
1. Create and fix an MTU mismatch that leaves neighbors in Exchange and ExStart.
2. Create and fix an area mismatch.
3. Make the user LAN passive while continuing to advertise its network.
4. Enable SHA-256 authentication and diagnose missing authentication and a wrong key.
5. Compare the same silent failure without BFD and with BFD detection at 450 ms.

## Files
- lablib39.py: boots and connects the three routers.
- run_gt39.py: runs the complete test sequence and records ground_truth_outputs.txt.
- check_ospf39.py: checks the live routers after the final configuration.
- ground_truth_outputs.txt and ground_truth_silent_failure.txt: captured verification output. The separate silent-failure capture uses firewall drop rules to keep the interfaces up.
- r1_lesson39.rsc, r2_lesson39.rsc, r3_lesson39.rsc: final router exports. Exports hide authentication keys; add the key to each authenticated template before importing.
- Lesson_39_Cheat_Sheet.pdf: commands and explanations.

## Run
    python3 lablib39.py --status
    python3 run_gt39.py
    python3 run_gt39.py --keep

A fresh run of run_gt39.py recreates the lab virtual machines. Use --keep to reuse already running machines.
The key Lab39-Key is an example for this isolated lab only.
