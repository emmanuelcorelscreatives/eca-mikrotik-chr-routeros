#!/usr/bin/env python3
"""Automated verification of Stage 2 Finale solution against live CHR 7.25.3."""
import os, socket, subprocess, sys, threading, time
sys.path.insert(0, "/workspace/mikrotik-chr-course/lesson-10/lab")
from lablib import boot_vm, kill_vm, SerialClient, first_login, SSH_PORT, LAB

SOL_RSC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stage02_hardened.rsc")

def ssh_cmd(user, pw, cmd):
    ask = "/tmp/_verify_s2_ask.sh"
    with open(ask, "w") as f:
        f.write(f"#!/bin/sh\necho '{pw}'\n")
    os.chmod(ask, 0o700)
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ask, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":99"})
    r = subprocess.run(
        ["ssh", "-p", str(SSH_PORT), "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
         "-o", "LogLevel=ERROR", f"{user}@127.0.0.1", cmd],
        capture_output=True, text=True, env=env, timeout=15
    )
    os.remove(ask)
    return r.returncode, r.stdout.strip(), r.stderr.strip()

syslog_hits = []
stop = threading.Event()
def listener():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("0.0.0.0", 5140))
    s.settimeout(0.5)
    while not stop.is_set():
        try:
            d, _ = s.recvfrom(4096)
            syslog_hits.append(d.decode("utf-8", "replace").strip())
        except socket.timeout:
            pass
    s.close()

t = threading.Thread(target=listener, daemon=True)
t.start()

checks = []
try:
    boot_vm(fresh=True)
    c = SerialClient()
    first_login(c)
    for line in open(SOL_RSC):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        out = c.cmd(line)
        assert "bad " not in out.lower() and "failure:" not in out.lower(), f"Failed cmd: {line} -> {out}"

    # Encrypted backup & RSC export
    b_out = c.cmd('/system/backup/save name=edge01-stage2 encryption=aes-sha256 password=Stage2StrongPass!')
    assert "Configuration backup saved" in b_out
    c.cmd('/export file=edge01-stage2')
    files = c.cmd('/file/print')
    checks.append(("Encrypted .backup + .rsc created", "edge01-stage2.backup" in files and "edge01-stage2.rsc" in files))

    # RBAC checks
    users = c.cmd('/user/print')
    checks.append(("Default admin disabled + named users present", "X admin" in users and "audit-ro" in users and "corels-ops" in users))
    rc_ok, out_ok, _ = ssh_cmd("audit-ro", "AuditRead2026!", "/system/identity/print")
    rc_no, out_no, err_no = ssh_cmd("audit-ro", "AuditRead2026!", "/system/identity/set name=hacked")
    checks.append(("audit-ro read allowed & write denied (9)", rc_ok == 0 and "chr-edge-01" in out_ok and "not enough permissions (9)" in (out_no + err_no)))

    # NTP & Clock
    clk = c.cmd('/system/clock/print')
    ntp = c.cmd('/system/ntp/client/print')
    checks.append(("Timezone Africa/Lagos & NTP client enabled", "Africa/Lagos" in clk and "enabled: yes" in ntp))

    # Remote syslog
    ssh_cmd("corels-ops", "CorelsOps2026!", '/ip/firewall/address-list/add list=verify-s2 address=198.51.100.99')
    time.sleep(1.5)
    checks.append(("Live remote syslog delivered over UDP 5140", any("corels-ops" in m for m in syslog_hits)))

    # Cloud DDNS
    cld = c.cmd('/ip/cloud/print')
    checks.append(("IP Cloud ddns-enabled=yes configured", "ddns-enabled: yes" in cld))
    c.close()
finally:
    stop.set()
    kill_vm()

all_ok = True
for name, ok in checks:
    print(f"[{'PASS' if ok else 'FAIL'}] {name}")
    if not ok:
        all_ok = False
sys.exit(0 if all_ok else 1)
