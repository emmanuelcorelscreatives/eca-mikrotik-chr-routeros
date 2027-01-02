#!/usr/bin/env python3
"""Lesson 39 live health check: OSPF neighbors, authentication, passive LAN, BFD and routes."""
import sys
import lablib39 as L

def main():
    ok = True
    for n in L.ROUTERS:
        nb = L.ssh_run(n, "/routing/ospf/neighbor/print")
        full = nb.count('state="Full"')
        print(f"{n}: {full} Full OSPF neighbors")
        ok = ok and full == 2
    route = L.ssh_run("r1", "/ip/route/print where dst-address=10.255.39.3/32")
    direct = "10.39.13.2%ether3" in route
    print("r1 -> r3 loopback:", "direct via ether3" if direct else "not direct")
    bfd = L.ssh_run("r1", "/routing/bfd/session/print detail")
    up = "state=up" in bfd
    hold = next((t for t in bfd.split() if t.startswith("hold-time=")), "hold-time=none")
    print("r1 BFD:", "up" if up else "not up", hold)
    lan = L.ssh_run("r3", "/routing/ospf/interface/print detail where interface=lan0")
    passive = "state=passive" in lan
    print("r3 lan0:", "passive" if passive else "not passive")
    auth = all(L.ssh_run(n, "/routing/ospf/interface/print detail").count("auth=sha256") == 2 for n in L.ROUTERS)
    print("SHA-256 on every router link:", "yes" if auth else "no")
    ok = ok and direct and up and passive and auth
    print("RESULT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1

if __name__ == "__main__":
    sys.exit(main())
