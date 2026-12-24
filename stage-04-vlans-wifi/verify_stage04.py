#!/usr/bin/env python3
"""Stage 4 Capstone Automated Verifier — Emmanuel Corels Academy
Verifies 10 live 802.1Q VLAN, Inter-VLAN Routing, DHCP, L3 Firewall Isolation,
and RouterOS v7 CAPsMAN invariants across campus-gw, campus-sw, and campus-clients.
"""
import os, re, subprocess, sys, tempfile

PW = os.environ.get("ECA_LAB_PW", "CorelsLab2026!")
PORTS = {
    "campus-gw":      int(os.environ.get("GW_SSH",      "2401")),
    "campus-sw":      int(os.environ.get("SW_SSH",      "2402")),
    "campus-clients": int(os.environ.get("CLIENTS_SSH", "2403")),
}

def ssh_run(node, cmd, ask_path):
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ask_path, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    r = subprocess.run(
        ["ssh", "-p", str(PORTS[node]), "-o", "ConnectTimeout=5",
         "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
         "-o", "LogLevel=ERROR", "admin@127.0.0.1", cmd],
        capture_output=True, text=True, env=env, timeout=20
    )
    return r.stdout + r.stderr

def ping_loss(out):
    m = re.search(r"packet-loss=(\d+)%", out)
    return int(m.group(1)) if m else -1

def main():
    with tempfile.NamedTemporaryFile("w", delete=False) as tf:
        tf.write(f"#!/bin/sh\necho '{PW}'\n")
        ask_path = tf.name
    os.chmod(ask_path, 0o700)
    passed = 0
    total = 10
    try:
        def check(num, label, ok, detail=""):
            nonlocal passed
            status = "PASS" if ok else "FAIL"
            if ok:
                passed += 1
            print(f"[{status}] {num:02d}/{total} {label}" + (f" -> {detail}" if detail else ""))

        # 1. campus-sw bridge vlan-filtering + hardened port frame-types
        sw_br = ssh_run("campus-sw", "/interface/bridge/print where name=br-sw; /interface/bridge/port/print detail without-paging", ask_path)
        ok1 = ("vlan-filtering=yes" in sw_br and
               "admit-only-vlan-tagged" in sw_br and
               sw_br.count("admit-only-untagged-and-priority-tagged") >= 3 and
               "ingress-filtering=yes" in sw_br)
        check(1, "campus-sw 802.1Q vlan-filtering & strict access/trunk frame-types", ok1)

        # 2. campus-sw VLAN table includes 10, 20, 30, 99 + AP hybrid ether6
        sw_vl = ssh_run("campus-sw", "/interface/bridge/vlan/print detail without-paging", ask_path)
        ok2 = all(f"vlan-ids={v}" in sw_vl for v in ("10", "20", "30", "99")) and ("ether6" in sw_vl)
        check(2, "campus-sw VLAN table (10,20,30,99) & AP hybrid trunk (ether6)", ok2)

        # 3. campus-clients pulled live DHCP leases on Corp (10), Guest (20), IoT (30)
        cl_ip = ssh_run("campus-clients", "/ip/address/print without-paging", ask_path)
        m_corp = re.search(r"(10\.10\.10\.\d+)/24", cl_ip)
        m_guest = re.search(r"(10\.20\.20\.\d+)/24", cl_ip)
        m_iot = re.search(r"(10\.30\.30\.\d+)/24", cl_ip)
        ok3 = bool(m_corp and m_guest and m_iot)
        corp_ip = m_corp.group(1) if m_corp else "10.10.10.199"
        guest_ip = m_guest.group(1) if m_guest else "10.20.20.199"
        iot_ip = m_iot.group(1) if m_iot else "10.30.30.199"
        check(3, "Live DHCP leases across all 3 client VLANs", ok3, f"Corp={corp_ip}, Guest={guest_ip}, IoT={iot_ip}")

        # 4. Guest -> Corp BLOCKED (100% packet loss)
        p_gc = ssh_run("campus-clients", f"/ping vrf=vrf-guest {corp_ip} count=3", ask_path)
        l_gc = ping_loss(p_gc)
        check(4, f"L3 Isolation: Guest -> Corp ({corp_ip}) BLOCKED", l_gc == 100, f"loss={l_gc}%")

        # 5. IoT -> Corp BLOCKED (100% packet loss)
        p_ic = ssh_run("campus-clients", f"/ping vrf=vrf-iot {corp_ip} count=3", ask_path)
        l_ic = ping_loss(p_ic)
        check(5, f"L3 Isolation: IoT -> Corp ({corp_ip}) BLOCKED", l_ic == 100, f"loss={l_ic}%")

        # 6. Guest -> Mgmt (10.99.99.2) BLOCKED (100% packet loss)
        p_gm = ssh_run("campus-clients", "/ping vrf=vrf-guest 10.99.99.2 count=3", ask_path)
        l_gm = ping_loss(p_gm)
        check(6, "L3 Isolation: Guest -> Switch Mgmt (10.99.99.2) BLOCKED", l_gm == 100, f"loss={l_gm}%")

        # 7. Guest <-> IoT BLOCKED (100% packet loss)
        p_gi = ssh_run("campus-clients", f"/ping vrf=vrf-guest {iot_ip} count=3", ask_path)
        l_gi = ping_loss(p_gi)
        check(7, f"L3 Isolation: Guest -> IoT ({iot_ip}) BLOCKED", l_gi == 100, f"loss={l_gi}%")

        # 8. Corp & Guest -> Upstream/Internet (10.0.2.2) ALLOWED (0% packet loss)
        p_cw = ssh_run("campus-clients", "/ping vrf=vrf-corp 10.0.2.2 count=3", ask_path)
        p_gw = ssh_run("campus-clients", "/ping vrf=vrf-guest 10.0.2.2 count=3", ask_path)
        l_cw, l_gw = ping_loss(p_cw), ping_loss(p_gw)
        check(8, "Uplink Egress: Corp & Guest -> Upstream (10.0.2.2) ALLOWED", l_cw == 0 and l_gw == 0, f"Corp={l_cw}%, Guest={l_gw}%")

        # 9. Hardened CAPsMAN v7 locked to vlan99-mgmt with auto TLS certs
        caps = ssh_run("campus-gw", "/interface/wifi/capsman/print; /certificate/print without-paging", ask_path)
        ok9 = ("enabled: yes" in caps and "interfaces: vlan99-mgmt" in caps and
               "ca-certificate: auto" in caps and "certificate: auto" in caps and
               "WiFi-CAPsMAN" in caps)
        check(9, "CAPsMAN v7 locked strictly to vlan99-mgmt + auto TLS certs", ok9)

        # 10. Modular wifi-qcom Multi-SSID profiles (ECA-Corp, ECA-Guest, ECA-IoT) + client-isolation
        wcfg = ssh_run("campus-gw", "/interface/wifi/configuration/print without-paging; /interface/wifi/datapath/print detail without-paging", ask_path)
        ok10 = all(s in wcfg for s in ("ECA-Corp", "ECA-Guest", "ECA-IoT")) and wcfg.count("client-isolation=yes") >= 2
        check(10, "Modular Wi-Fi v7 profiles (ECA-Corp/Guest/IoT) & client-isolation", ok10)

        print(f"\nRESULT: {passed}/{total} checks passed.")
        return 0 if passed == total else 1
    finally:
        try: os.unlink(ask_path)
        except OSError: pass

if __name__ == "__main__":
    sys.exit(main())
