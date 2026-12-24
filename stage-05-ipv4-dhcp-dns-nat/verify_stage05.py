#!/usr/bin/env python3
"""
Emmanuel Corels Academy — Stage 5 Capstone Verifier (verify_stage05.py)
Verifies all 10 live checks across the 4-node RouterOS 7.25.3 CHR Small-Office & ISP Edge NAT lab:
  1. IPv4 & ARP Hardening (bridge-lan arp=reply-only + static ARP for app-server 10.50.10.50 + ping)
  2. DHCP Server (add-arp=yes) + bound static lease 10.50.10.10 on office-lan
  3. DHCP Relay active on bridge-branch (10.50.30.1 -> 10.50.10.50)
  4. RouterOS DNS Server (allow-remote-requests=yes) + upstream ext.ecacorp.lab -> 198.51.100.80
  5. Split-Horizon DNS (portal.ecacorp.lab -> 10.50.10.50 inside, 203.0.113.2 outside)
  6. Deterministic Source NAT (src-nat 203.0.113.2 on ether2) + outbound HTTP 200 to 198.51.100.80
  7. External Destination NAT (203.0.113.2:8080 -> 10.50.10.50:80) + HTTP 200 from isp-edge
  8. Hairpin NAT (10.50.10.0/24 -> 10.50.10.0/24 masquerade on bridge-lan) + HTTP 200 from office-lan
  9. CGNAT RFC 6598 (100.64.25.2 -> 198.51.100.25:20000-21999 on isp-edge) + ping via CGNAT uplink
 10. Live NAT counters incremented on both pub-8080-to-app and hairpin-nat-lan
"""
import os, re, subprocess, sys

PW = os.environ.get("ECA_LAB_PW", "CorelsLab2026!")
PORTS = {
    "isp-edge":   int(os.environ.get("ECA_PORT_ISP", "2541")),
    "office-gw":  int(os.environ.get("ECA_PORT_GW",  "2542")),
    "office-lan": int(os.environ.get("ECA_PORT_LAN", "2543")),
    "app-server": int(os.environ.get("ECA_PORT_APP", "2544")),
}
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")

def ssh(node, cmd, timeout=20):
    ask = "/tmp/.eca_s5_askpass.sh"
    if not os.path.exists(ask):
        with open(ask, "w") as f:
            f.write(f"#!/bin/sh\nprintf '%s\\n' '{PW}'\n")
        os.chmod(ask, 0o700)
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ask, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    res = subprocess.run(
        [
            "ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
            "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=8", "-o", "NumberOfPasswordPrompts=1", "-o", "ControlMaster=auto", "-o", "ControlPath=/tmp/eca_s5_mux_%p", "-o", "ControlPersist=5m",
            "-p", str(PORTS[node]), "admin+ct@127.0.0.1", cmd,
        ],
        capture_output=True, text=True, env=env, timeout=timeout,
    )
    return ANSI_RE.sub("", res.stdout + res.stderr)

def run_checks():
    results = []
    def record(num, title, ok, detail):
        tag = "PASS" if ok else "FAIL"
        results.append((num, title, ok, detail))
        print(f"  [{tag}] Check {num:02d}: {title} — {detail}", flush=True)

    # 1. ARP Hardening + static ARP + ping 10.50.10.50
    br = ssh("office-gw", "/interface/bridge/print detail where name=bridge-lan")
    arp = ssh("office-gw", "/ip/arp/print detail where address=10.50.10.50")
    p_app = ssh("office-gw", "/ping 10.50.10.50 count=2")
    ok1 = ("arp=reply-only" in br) and ("52:54:00:25:04:02" in arp) and ("received=2" in p_app)
    record(1, "IPv4 & ARP Hardening (L21)", ok1,
           f"reply-only={'yes' if 'arp=reply-only' in br else 'no'}, static-arp={'yes' if '52:54:00:25:04:02' in arp else 'no'}, ping={'2/2' if 'received=2' in p_app else 'failed'}")

    # 2. DHCP Server add-arp=yes + static lease 10.50.10.10 bound on office-lan
    ds = ssh("office-gw", "/ip/dhcp-server/print detail where name=dhcp-office")
    dc = ssh("office-lan", "/ip/dhcp-client/print detail where interface=ether2")
    ok2 = ("add-arp=yes" in ds) and ("status=bound" in dc) and ("10.50.10.10/24" in dc)
    record(2, "DHCP Server add-arp=yes & Static Lease (L22)", ok2,
           f"add-arp={'yes' if 'add-arp=yes' in ds else 'no'}, lease={'10.50.10.10/24 bound' if ('status=bound' in dc and '10.50.10.10/24' in dc) else 'missing/unbound'}")

    # 3. DHCP Relay active on bridge-branch
    dr = ssh("office-gw", "/ip/dhcp-relay/print detail where name=relay-branch")
    ok3 = ("bridge-branch" in dr) and ("10.50.10.50" in dr) and ("10.50.30.1" in dr) and ("X " not in dr) and ("disabled=yes" not in dr)
    record(3, "DHCP Relay Active on bridge-branch (L22)", ok3,
           "relay-branch enabled (10.50.30.1 -> 10.50.10.50)" if ok3 else "relay-branch disabled or misconfigured")

    # 4. RouterOS DNS Server + external resolution via 10.50.10.1
    dns = ssh("office-gw", "/ip/dns/print")
    r_ext = ssh("office-lan", ":put [:resolve ext.ecacorp.lab server=10.50.10.1]")
    ok4 = ("allow-remote-requests: yes" in dns) and ("198.51.100.80" in r_ext)
    record(4, "RouterOS DNS Server & Remote Requests (L23)", ok4,
           f"remote-req={'yes' if 'allow-remote-requests: yes' in dns else 'no'}, ext.ecacorp.lab={r_ext.strip() or 'TIMEOUT'}")

    # 5. Split-Horizon DNS (internal 10.50.10.50 vs external 203.0.113.2)
    r_in = ssh("office-lan", ":put [:resolve portal.ecacorp.lab server=10.50.10.1]")
    r_out = ssh("isp-edge", ":put [:resolve portal.ecacorp.lab server=203.0.113.1]")
    ok5 = ("10.50.10.50" in r_in) and ("203.0.113.2" in r_out)
    record(5, "Split-Horizon DNS (L23)", ok5,
           f"internal={r_in.strip() or 'FAIL'}, external={r_out.strip() or 'FAIL'}")

    # 6. Deterministic Source NAT on ether2 + outbound HTTP 200 to 198.51.100.80
    nat = ssh("office-gw", "/ip/firewall/nat/print detail")
    f_out = ssh("office-lan", '/tool/fetch url="http://198.51.100.80/" output=none')
    ok6 = ("action=src-nat" in nat and "to-addresses=203.0.113.2" in nat and "out-interface=ether2" in nat) and ("status: finished" in f_out)
    record(6, "Deterministic Source NAT (L24)", ok6,
           f"src-nat=203.0.113.2, outbound-fetch={'HTTP OK' if 'status: finished' in f_out else 'FAIL'}")

    # 7. External Destination NAT (203.0.113.2:8080 -> 10.50.10.50:80)
    f_dst = ssh("isp-edge", '/tool/fetch url="http://203.0.113.2:8080/" output=none')
    ok7 = ("action=dst-nat" in nat and "to-addresses=10.50.10.50" in nat) and ("status: finished" in f_dst)
    record(7, "External Destination NAT Port Forward (L24)", ok7,
           f"isp-edge->203.0.113.2:8080={'HTTP OK' if 'status: finished' in f_dst else 'FAIL'}")

    # 8. Hairpin NAT (office-lan -> 203.0.113.2:8080)
    f_hp = ssh("office-lan", '/tool/fetch url="http://203.0.113.2:8080/" output=none')
    ok8 = ("hairpin-nat-lan" in nat and "out-interface=bridge-lan" in nat) and ("status: finished" in f_hp)
    record(8, "Hairpin NAT LAN-to-WAN-to-LAN Fix (L24)", ok8,
           f"office-lan->203.0.113.2:8080={'HTTP OK' if 'status: finished' in f_hp else 'FAIL'}")

    # 9. CGNAT RFC 6598 Deterministic Port Blocks on isp-edge
    cnat = ssh("isp-edge", "/ip/firewall/nat/print detail")
    p_cg = ssh("office-gw", "/ping 198.51.100.81 src-address=100.64.25.2 count=2")
    ok9 = ("100.64.25.2" in cnat and "20000-21999" in cnat and "198.51.100.25" in cnat) and ("received=2" in p_cg)
    record(9, "CGNAT RFC 6598 Deterministic Port Blocks (L24)", ok9,
           f"rules={'20000-21999 OK' if '20000-21999' in cnat else 'MISSING'}, cgnat-ping={'2/2' if 'received=2' in p_cg else 'FAIL'}")

    # 10. Live NAT counters on pub-8080-to-app and hairpin-nat-lan
    st_dst = ssh("office-gw", ':put [/ip/firewall/nat/get [find comment="pub-8080-to-app"] packets]')
    st_hp  = ssh("office-gw", ':put [/ip/firewall/nat/get [find comment="hairpin-nat-lan"] packets]')
    try:
        c_dst = int(st_dst.strip().splitlines()[-1])
    except Exception:
        c_dst = 0
    try:
        c_hp = int(st_hp.strip().splitlines()[-1])
    except Exception:
        c_hp = 0
    ok10 = (c_dst > 0) and (c_hp > 0)
    record(10, "Live NAT Packet Counters Verified (L24)", ok10,
           f"pub-8080-to-app={c_dst} pkts, hairpin-nat-lan={c_hp} pkts")

    passed = sum(1 for _, _, ok, _ in results if ok)
    print(f"\nSTAGE 5 VERIFICATION SUMMARY: {passed}/10 checks PASSED", flush=True)
    return passed == 10

if __name__ == "__main__":
    print("=== Emmanuel Corels Academy — Stage 5 Capstone Verifier ===", flush=True)
    sys.exit(0 if run_checks() else 1)
