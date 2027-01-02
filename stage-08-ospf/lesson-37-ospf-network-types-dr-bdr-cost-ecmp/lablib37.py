#!/usr/bin/env python3
"""Lesson 37 (Stage 8) lab: 3-CHR QEMU RouterOS v7 OSPF v2 - network types, DR/BDR, cost, ECMP
on RouterOS CHR 7.25.3. Verified on the Lesson 37 lab.

Topology:
  broadcast segment 10.37.123.0/24 via l2hub37.py: r1 ether2 .1, r2 ether2 .2, r3 ether2 .3
  link12 ptp: r1 ether3 10.37.12.1/30 <---> r2 ether3 10.37.12.2/30
  link13 ptp: r1 ether4 10.37.13.1/30 <---> r3 ether3 10.37.13.2/30
  link23 ptp: r2 ether4 10.37.23.2/30 <---> r3 ether4 10.37.23.3/30
  loopbacks (bridge "lo", router-ids): r1 10.255.37.1, r2 10.255.37.2, r3 10.255.37.3

Ports (non-conflicting with L32-L36):
  SSH 3111-3113, WWW 8421-8423, SSL 8431-8433, Serial 4771-4773, UDP 30381-30392.
"""
import concurrent.futures as cf, glob, os, re, socket, subprocess, time

D = "/workspace/mikrotik-chr-course/lesson-37"
LAB = f"{D}/lab"
BASE_IMG = "/workspace/mikrotik-chr-course/lesson-06/lab/chr-7.25.3.img"
PW = "CorelsLab2026!"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")
ASKPASS_PATH = f"{LAB}/.askpass.sh"

NODES = {
    "r1": {
        "disk": f"{LAB}/chr-r1.qcow2",
        "ssh": 3111, "www": 8421, "ssl": 8431, "ser": 4771,
        "mgmt_mac": "52:54:00:37:01:01",
        "links": [
            # (id, local udp port, remote udp port, mac)
            ("segment", 30381, 30384, "52:54:00:37:01:02"),   # -> L2 hub port for r1
            ("link12", 30387, 30388, "52:54:00:37:01:03"),
            ("link13", 30389, 30390, "52:54:00:37:01:04"),
        ],
    },
    "r2": {
        "disk": f"{LAB}/chr-r2.qcow2",
        "ssh": 3112, "www": 8422, "ssl": 8432, "ser": 4772,
        "mgmt_mac": "52:54:00:37:02:01",
        "links": [
            ("segment", 30382, 30385, "52:54:00:37:02:02"),
            ("link12", 30388, 30387, "52:54:00:37:02:03"),
            ("link23", 30391, 30392, "52:54:00:37:02:04"),
        ],
    },
    "r3": {
        "disk": f"{LAB}/chr-r3.qcow2",
        "ssh": 3113, "www": 8423, "ssl": 8433, "ser": 4773,
        "mgmt_mac": "52:54:00:37:03:01",
        "links": [
            ("segment", 30383, 30386, "52:54:00:37:03:02"),
            ("link13", 30390, 30389, "52:54:00:37:03:03"),
            ("link23", 30392, 30391, "52:54:00:37:03:04"),
        ],
    },
}

HUB_PID = f"{LAB}/l2hub37.pid"

def start_hub():
    """Start the user-space L2 hub that makes ether2 of all three routers one broadcast segment."""
    stop_hub()
    os.makedirs(LAB, exist_ok=True)
    logf = open(f"{LAB}/l2hub37.log", "ab")
    p = subprocess.Popen(["python3", f"{D}/l2hub37.py"], stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, start_new_session=True)
    Path = __import__("pathlib").Path
    Path(HUB_PID).write_text(str(p.pid))
    time.sleep(0.5)

def stop_hub():
    try:
        pid = int(open(HUB_PID).read().strip())
        os.kill(pid, 15)
    except Exception:
        pass
    subprocess.run(["pkill", "-f", "lesson-37/l2hub37.py"], capture_output=True)

def clean(s):
    return ANSI_RE.sub("", s)

def kill_vms():
    stop_hub()
    subprocess.run(["pkill", "-9", "-f", "lesson-37/lab/chr-"], capture_output=True)
    time.sleep(0.5)

def stop_vms():
    subprocess.run(["pkill", "-STOP", "-f", "lesson-37/lab/chr-"], capture_output=True)

def resume_vms():
    subprocess.run(["pkill", "-CONT", "-f", "lesson-37/lab/chr-"], capture_output=True)
    time.sleep(0.5)

def drop_ssh_mux():
    for p in glob.glob("/tmp/eca_l37_mux_*"):
        try:
            os.unlink(p)
        except OSError:
            pass

def boot_one(name, fresh=True):
    os.makedirs(LAB, exist_ok=True)
    cfg = NODES[name]
    if fresh or not os.path.exists(cfg["disk"]):
        if os.path.exists(cfg["disk"]):
            os.unlink(cfg["disk"])
        subprocess.run(["qemu-img", "create", "-f", "qcow2", "-b", BASE_IMG, "-F", "raw", cfg["disk"]], check=True, capture_output=True)
    cmd = [
        "qemu-system-x86_64", "-cpu", "qemu64", "-m", "256", "-smp", "1", "-nographic",
        "-drive", f"file={cfg['disk']},format=qcow2,if=virtio",
        "-netdev", f"user,id=mgmt,hostfwd=tcp:127.0.0.1:{cfg['ssh']}-:22,hostfwd=tcp:127.0.0.1:{cfg['www']}-:80,hostfwd=tcp:127.0.0.1:{cfg['ssl']}-:443",
        "-device", f"e1000,netdev=mgmt,mac={cfg['mgmt_mac']},addr=0x4,romfile=",
    ]
    for idx, (lid, lport, rport, mac) in enumerate(cfg["links"], start=5):
        cmd += [
            "-netdev", f"socket,id={lid},udp=127.0.0.1:{rport},localaddr=127.0.0.1:{lport}",
            "-device", f"e1000,netdev={lid},mac={mac},addr=0x{idx},romfile=",
        ]
    cmd += ["-serial", f"tcp:127.0.0.1:{cfg['ser']},server=on,wait=off"]
    logf = open(f"{LAB}/{name}.qemu.log", "wb")
    subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=logf, stderr=logf, start_new_session=True)

class SerialClient:
    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=10)
        self.s.settimeout(1.0)
        self.buf = ""

    def send(self, text):
        self.s.sendall(text.encode())

    def wait_for(self, needles, timeout=60.0):
        end = time.time() + timeout
        while time.time() < end:
            try:
                chunk = self.s.recv(4096)
                if chunk:
                    self.buf += clean(chunk.decode(errors="ignore"))
                    low = self.buf.lower()
                    for n in needles:
                        if n.lower() in low:
                            out = self.buf
                            self.buf = ""
                            return out
            except socket.timeout:
                pass
        out = self.buf
        self.buf = ""
        return out

    def cmd(self, line, timeout=20.0):
        self.send(line + "\r")
        return self.wait_for(["] >"], timeout=timeout)

    def close(self):
        try:
            self.s.close()
        except Exception:
            pass

def _ensure_askpass():
    os.makedirs(LAB, exist_ok=True)
    if not os.path.exists(ASKPASS_PATH):
        with open(ASKPASS_PATH, "w") as f:
            f.write(f"#!/bin/sh\necho '{PW}'\n")
        os.chmod(ASKPASS_PATH, 0o700)

def wait_ssh_banner(name, timeout=120):
    port = NODES[name]["ssh"]
    end = time.time() + timeout
    while time.time() < end:
        try:
            s = socket.create_connection(("127.0.0.1", port), timeout=5)
            s.settimeout(5)
            data = s.recv(64)
            s.close()
            if data.startswith(b"SSH-"):
                return True
        except Exception:
            pass
        time.sleep(1.5)
    raise RuntimeError(f"{name}: SSH banner on port {port} not seen within {timeout}s")

def ssh_run(name, command, user="admin+ct", timeout=30):
    _ensure_askpass()
    port = NODES[name]["ssh"]
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ASKPASS_PATH, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    cmd = [
        "ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
        "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=10", "-o", "NumberOfPasswordPrompts=1",
        "-o", "ControlMaster=auto", "-o", "ControlPath=/tmp/eca_l37_mux_%p_%r", "-o", "ControlPersist=10m",
        "-p", str(port), f"{user}@127.0.0.1", command,
    ]
    out = ""
    for attempt in range(5):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout)
            out = clean(res.stdout + res.stderr).strip()
        except subprocess.TimeoutExpired:
            out = "TIMEOUT"
        low = out.lower()
        # OSPF neighbor output contains "timeout=NN s"; that is not an SSH timeout (Lesson 36 bug).
        if "sent=" in low or not any(k in low for k in ("permission denied", "connection refused", "connection reset", "connection closed", "timed out", "timeout")) or ("timeout=" in low and "permission denied" not in low and "connection" not in low):
            return out
        drop_ssh_mux()
        time.sleep(1.5 * (attempt + 1))
    return out

def normalize_nics(c, name):
    cfg = NODES[name]
    want = [("ether1", cfg["mgmt_mac"])]
    for i, (_, _, _, mac) in enumerate(cfg["links"], start=2):
        want.append((f"ether{i}", mac))
    for i, (_, mac) in enumerate(want, start=1):
        c.cmd(f'/interface/ethernet/set [find where mac-address="{mac}"] name=tmp{i}', timeout=10)
    for i, (eth, mac) in enumerate(want, start=1):
        c.cmd(f'/interface/ethernet/set [find where name="tmp{i}"] name={eth}', timeout=10)
    c.cmd('/ip/dhcp-client/set [find] interface=ether1 add-default-route=no', timeout=10)

def first_login(name, timeout=180):
    port = NODES[name]["ser"]
    for _ in range(40):
        try:
            c = SerialClient(port)
            break
        except Exception:
            time.sleep(0.5)
    else:
        raise RuntimeError(f"{name}: serial port {port} never opened")
    buf = c.wait_for(["login:"], timeout=120)
    if "login:" not in buf.lower():
        raise RuntimeError(f"{name} never reached login: prompt! buf={buf[-300:]!r}")
    c.send("admin+ct\r")
    buf = c.wait_for(["password:"], timeout=45)
    c.send("\r")
    buf = c.wait_for(["software license", "new password", "] >"], timeout=60)
    if "software license" in buf.lower():
        c.send("n")
        buf = c.wait_for(["new password", "] >"], timeout=45)
    if "new password" in buf.lower():
        c.send(PW + "\r")
        c.wait_for(["repeat new password"], timeout=30)
        c.send(PW + "\r")
        buf = c.wait_for(["] >"], timeout=45)
    if "] >" not in buf:
        raise RuntimeError(f"{name} never reached CLI prompt! buf={buf[-300:]!r}")
    c.cmd(f"/system/identity/set name={name}", timeout=20)
    normalize_nics(c, name)
    c.cmd("/ip/service/set ssh disabled=no port=22", timeout=10)
    print(f"READY: {name}", flush=True)
    return c

ROUTERS = {
    # name: (loopback/router-id, [(iface, address, comment)])
    "r1": ("10.255.37.1", [("ether2", "10.37.123.1/24", "Broadcast-Segment"), ("ether3", "10.37.12.1/30", "PTP-To-r2"), ("ether4", "10.37.13.1/30", "PTP-To-r3")]),
    "r2": ("10.255.37.2", [("ether2", "10.37.123.2/24", "Broadcast-Segment"), ("ether3", "10.37.12.2/30", "PTP-To-r1"), ("ether4", "10.37.23.2/30", "PTP-To-r3")]),
    "r3": ("10.255.37.3", [("ether2", "10.37.123.3/24", "Broadcast-Segment"), ("ether3", "10.37.13.2/30", "PTP-To-r1"), ("ether4", "10.37.23.3/30", "PTP-To-r2")]),
}

def clear_ospf(node):
    for c in [
        "/routing/ospf/interface-template/remove [find]",
        "/routing/ospf/area/remove [find]",
        "/routing/ospf/instance/remove [find]",
    ]:
        ssh_run(node, c)

def configure_base_topology():
    """Idempotent baseline: segment, ptp link and loopback addresses only; no OSPF, no static routes."""
    resume_vms()
    drop_ssh_mux()
    for name, (lo, links) in ROUTERS.items():
        clear_ospf(name)
        cmds = [
            "/ip/firewall/filter/remove [find]",
            "/ip/route/remove [find where static]",
            "/ip/address/remove [find where interface!=ether1]",
            "/interface/bridge/remove [find]",
            "/interface/ethernet/enable [find]",
            '/interface/bridge/add name=lo comment="Loopback-Router-ID"',
            f'/ip/address/add address={lo}/32 interface=lo comment="Loopback"',
        ]
        for iface, addr, comment in links:
            cmds.append(f'/interface/ethernet/set [find default-name={iface}] disabled=no comment="{comment}"')
            cmds.append(f'/ip/address/add address={addr} interface={iface} comment="{comment}"')
        for c in cmds:
            ssh_run(name, c)

def reset_to_base():
    """Remove OSPF everywhere and re-enable all links."""
    resume_vms()
    drop_ssh_mux()
    for name in ROUTERS:
        clear_ospf(name)
        ssh_run(name, "/interface/ethernet/enable [find]")

def boot_all(fresh=True):
    kill_vms()
    drop_ssh_mux()
    start_hub()
    for n in NODES:
        boot_one(n, fresh=fresh)
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(first_login, n) for n in NODES]
        clients = [f.result() for f in futs]
    for c in clients:
        c.close()
    for n in NODES:
        wait_ssh_banner(n)
    if fresh:
        configure_base_topology()
    print("ALL 3 NODES READY", flush=True)

if __name__ == "__main__":
    import sys
    if sys.argv[1:] == ["--status"]:
        # Read-only check of the existing routers; does not boot or reconfigure them.
        failed = False
        for n, cfg in NODES.items():
            identity = ssh_run(n, "/system/identity/print")
            print(f"{n} (SSH {cfg['ssh']}): {' '.join(identity.split())}")
            # Show the live OSPF state so the status check fills the terminal.
            for cmd in ("/routing/ospf/interface/print", "/routing/ospf/neighbor/print"):
                print(f"[{n}] {cmd}")
                print(ssh_run(n, cmd).rstrip())
            if n not in identity or any(e in identity.lower() for e in ("timeout", "refused", "denied")):
                failed = True
        sys.exit(1 if failed else 0)
    boot_all(fresh=True)
