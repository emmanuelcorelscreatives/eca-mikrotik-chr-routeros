#!/usr/bin/env python3
"""Lesson 37 user-space L2 hub: one broadcast segment for r1/r2/r3 ether2 (QEMU socket UDP links).

QEMU side for router i:  -netdev socket,udp=127.0.0.1:<hub port i>,localaddr=127.0.0.1:<vm port i>
The hub binds each hub port and learns the VM's source address from the first frame it receives.
Every Ethernet frame from one router is flooded to the other two, like a real hub, so ARP,
broadcast and OSPF multicast (224.0.0.5 / 224.0.0.6) reach all three routers.
No root, no tap, no bridge.
"""
import selectors, socket, sys

# hub port -> router name
PORTS = {30384: "r1", 30385: "r2", 30386: "r3"}

def main():
    sel = selectors.DefaultSelector()
    socks = {}
    peer = {}
    for port, name in PORTS.items():
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.bind(("127.0.0.1", port))
        s.setblocking(False)
        socks[name] = s
        sel.register(s, selectors.EVENT_READ, name)
    print("l2hub37 ready on", sorted(PORTS), flush=True)
    count = 0
    while True:
        for key, _ in sel.select():
            name = key.data
            try:
                frame, addr = key.fileobj.recvfrom(65535)
            except BlockingIOError:
                continue
            peer[name] = addr
            count += 1
            for other, s in socks.items():
                if other != name and other in peer:
                    try:
                        s.sendto(frame, peer[other])
                    except OSError as e:
                        print("send error", other, e, flush=True)
            if count % 500 == 0:
                print(f"frames forwarded: {count}", flush=True)

if __name__ == "__main__":
    sys.exit(main())
