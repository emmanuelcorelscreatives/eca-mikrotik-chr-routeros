#!/usr/bin/env python3
"""Stage 3 Capstone Automated Verifier — Emmanuel Corels Academy
Checks 8 live Layer 2 resilience & security invariants across core-1, core-2, acc-1, and host-a.
"""
import os, subprocess, sys, tempfile

PW = os.environ.get("ECA_LAB_PW", "CorelsLab2026!")
PORTS = {
    "core-1": int(os.environ.get("CORE1_SSH", "2271")),
    "core-2": int(os.environ.get("CORE2_SSH", "2272")),
    "acc-1":  int(os.environ.get("ACC1_SSH",  "2273")),
    "host-a": int(os.environ.get("HOSTA_SSH", "2274")),
}

def ssh_run(node, cmd, ask_path):
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ask_path, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    r = subprocess.run(
        ["ssh", "-p", str(PORTS[node]), "-o", "ConnectTimeout=5",
         "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
         "-o", "LogLevel=ERROR", "admin@127.0.0.1", cmd],
        capture_output=True, text=True, env=env, timeout=15
    )
    return r.stdout + r.stderr

def main():
    with tempfile.NamedTemporaryFile("w", delete=False) as tf:
        tf.write(f"#!/bin/sh\necho '{PW}'\n")
        ask_path = tf.name
    os.chmod(ask_path, 0o700)
    passed = 0
    total = 8
    try:
        def check(num, label, ok, detail=""):
            nonlocal passed
            status = "PASS" if ok else "FAIL"
            if ok:
                passed += 1
            print(f"[{status}] {num}/8 {label}" + (f" -> {detail}" if detail else ""))

        c1_br = ssh_run("core-1", "/interface/bridge/monitor br-campus once without-paging", ask_path)
        check(1, "core-1 is deterministic RSTP Root Bridge (0x1000)",
              "root-bridge: yes" in c1_br and "0x1000.02:15:00:00:00:01" in c1_br,
              "root-bridge=yes, bridge-id=0x1000")

        c1_bond = ssh_run("core-1", "/interface/bonding/monitor bond-core once without-paging", ask_path)
        check(2, "core-1 bond-core 802.3ad LACP active on ether2 + ether3",
              "mode: 802.3ad" in c1_bond and "ether2" in c1_bond and "ether3" in c1_bond,
              "mode=802.3ad, active-ports=ether2,ether3")

        c2_bond = ssh_run("core-2", "/interface/bonding/monitor bond-core once without-paging", ask_path)
        check(3, "core-2 bond-core 802.3ad LACP active on ether2 + ether3",
              "mode: 802.3ad" in c2_bond and "ether2" in c2_bond and "ether3" in c2_bond,
              "mode=802.3ad, active-ports=ether2,ether3")

        a1_mon = ssh_run("acc-1", "/interface/bridge/port/monitor [find where interface=ether2 or interface=ether3] once without-paging", ask_path)
        check(4, "acc-1 dual uplinks: ether2=root-port, ether3=alternate-port",
              "root-port" in a1_mon and "alternate-port" in a1_mon,
              "primary forwarding + backup ready")

        c1_cfg = ssh_run("core-1", "/interface/bridge/print detail without-paging", ask_path)
        a1_cfg = ssh_run("acc-1", "/interface/bridge/print detail without-paging", ask_path)
        check(5, "DHCP Snooping & IGMP Snooping enabled campus-wide",
              "dhcp-snooping=yes" in c1_cfg and "igmp-snooping=yes" in c1_cfg and "dhcp-snooping=yes" in a1_cfg,
              "dhcp-snooping=yes, igmp-snooping=yes")

        a1_ports = ssh_run("acc-1", "/interface/bridge/port/print detail without-paging", ask_path)
        check(6, "acc-1 uplinks trusted=yes & access ether4 isolated (horizon=1)",
              "trusted=yes" in a1_ports and "horizon=1" in a1_ports,
              "uplinks trusted, ether4 horizon=1")

        check(7, "acc-1 access ether4 hardened with edge=yes & bpdu-guard=yes",
              "edge=yes" in a1_ports and "bpdu-guard=yes" in a1_ports,
              "edge=yes, bpdu-guard=yes")

        ha_dhcp = ssh_run("host-a", "/ip/dhcp-client/print detail without-paging where interface=ether2", ask_path)
        ha_ping = ssh_run("host-a", "/ping 10.15.0.1 count=3", ask_path)
        check(8, "host-a bound to 10.15.0.x from core-1 & reaches 10.15.0.1 (0% loss)",
              "status=bound" in ha_dhcp and "dhcp-server=10.15.0.1" in ha_dhcp and "packet-loss=0%" in ha_ping,
              "DHCP bound + 0% ping loss")

        print(f"\nSTAGE 3 SCORE: {passed}/{total} PASSED")
        return 0 if passed == total else 1
    finally:
        try: os.remove(ask_path)
        except OSError: pass

if __name__ == "__main__":
    sys.exit(main())
