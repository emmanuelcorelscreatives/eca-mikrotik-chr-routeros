# Lesson 36 — Single-Area OSPF v2 in RouterOS v7: Instances, Areas & Templates

**Stage 8:** Dynamic Routing with OSPF v2 & v3  
**Platform:** MikroTik CHR 7.25.3 (3-node QEMU lab: `r1`, `r2`, `r3` in a triangle, all links in backbone area 0.0.0.0)  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy)

> Pre-production draft: the `.rsc` files are the planned configuration. They will be replaced by the verified `/export` from `run_gt36.py` once the ground-truth run is done.

## Lab Topology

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

## What You Build
1. **Failure-first:** the RouterOS v6 `/routing ospf network add` command no longer exists in v7, and an interface template added before its area fails. OSPF v7 is built in the order instance, area, interface templates.
2. **Instance:** `/routing ospf instance add name=ospf-v2 version=2 router-id=<loopback>`
3. **Area:** `/routing ospf area add name=backbone area-id=0.0.0.0 instance=ospf-v2`
4. **Interface templates:** `/routing ospf interface-template add area=backbone interfaces=ether2,ether3` and `... interfaces=lo,ether4 passive`
5. **Checks:** `/routing ospf interface print`, `/routing ospf neighbor print` (Full), `/routing ospf lsa print` (router LSAs), `/ip route print where ospf` (distance 110).
6. **Reconvergence:** disable the direct r1–r3 link and watch the route to 192.168.38.0/24 move via r2, then restore it.

## Files
- `r1_lesson36.rsc`, `r2_lesson36.rsc`, `r3_lesson36.rsc`: per-router configuration
- `lablib36.py`: 3-node QEMU CHR lab runner (triangle wiring, baseline addresses and loopbacks)
- `run_gt36.py`: runs every lesson command in order and writes `ground_truth_outputs.txt`
- `ground_truth_outputs.txt`: captured CLI output (added after the ground-truth run)

Open this folder in Visual Studio Code to browse the files and run `python3 run_gt36.py` from the integrated terminal.

With the lab already running, these read-only commands check the existing routers without rebooting them or changing the saved ground truth:

- python3 lablib36.py --status
- python3 run_gt36.py --verify
