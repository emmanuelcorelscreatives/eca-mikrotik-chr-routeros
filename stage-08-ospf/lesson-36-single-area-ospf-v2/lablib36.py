#!/usr/bin/env python3
"""Lesson 36 (Stage 8) lab: 3-CHR QEMU RouterOS v7 single-area OSPF v2 (instances, areas, templates)
on RouterOS CHR 7.25.3.

Topology (socket/UDP L2 links, triangle, all links in backbone area 0.0.0.0):
  r1 ether2 10.36.12.1/30 <---> ether2 10.36.12.2/30 r2
  r1 ether3 10.36.13.1/30 <---> ether2 10.36.13.2/30 r3
  r2 ether3 10.36.23.1/30 <---> ether3 10.36.23.2/30 r3
  loopbacks (bridge "lo"): r1 10.255.36.1/32, r2 10.255.36.2/32, r3 10.255.36.3/32  (router-ids)
  LANs on ether4:          r1 192.168.36.1/24, r2 192.168.37.1/24, r3 192.168.38.1/24
  LAN ports ether4 are wired to otherwise-unused UDP ports so each LAN is a real link.

Ports (non-conflicting with L31-L35):
  SSH 3101-3103, WWW 8361-8363, SSL 8401-8403, Serial 4761-4763, UDP 30361-30372.
"""
import concurrent.futures as cf, glob, os, re, socket, subprocess, time

D = "/workspace/mikrotik-chr-course/lesson-36"
LAB = f"{D}/lab"
BASE_IMG = "/workspace/mikrotik-chr-course/lesson-06/lab/chr-7.25.3.img"
PW = "CorelsLab2026!"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")
ASKPASS_PATH = f"{LAB}/.askpass.sh"

NODES = {
    "r1": {
        "disk": f"{LAB}/chr-r1.qcow2",
        "ssh": 3101, "www": 8361, "ssl": 8401, "ser": 4761,
        "mgmt_mac": "52:54:00:36:01:01",
        "links": [
            ("link12", 30361, 30362, "52:54:00:36:01:02"),
            ("link13", 30363, 30364, "52:54:00:36:01:03"),
            ("lan1", 30367, 30368, "52:54:00:36:01:04"),
        ],
    },
    "r2": {
        "disk": f"{LAB}/chr-r2.qcow2",
        "ssh": 3102, "www": 8362, "ssl": 8402, "ser": 4762,
        "mgmt_mac": "52:54:00:36:02:01",
        "links": [
            ("link12", 30362, 30361, "52:54:00:36:02:02"),
            ("link23", 30365, 30366, "52:54:00:36:02:03"),
            ("lan2", 30369, 30370, "52:54:00:36:02:04"),
        ],
    },
    "r3": {
        "disk": f"{LAB}/chr-r3.qcow2",
        "ssh": 3103, "www": 8363, "ssl": 8403, "ser": 4763,
        "mgmt_mac": "52:54:00:36:03:01",
        "links": [
            ("link13", 30364, 30363, "52:54:00:36:03:02"),
            ("link23", 30366, 30365, "52:54:00:36:03:03"),
            ("lan3", 30371, 30372, "52:54:00:36:03:04"),
        ],
    },
}

def clean(s):
    return ANSI_RE.sub("", s)

def kill_vms():
    subprocess.run(["pkill", "-9", "-f", "lesson-36/lab/chr-"], capture_output=True)
    time.sleep(0.5)

def stop_vms():
    subprocess.run(["pkill", "-STOP", "-f", "lesson-36/lab/chr-"], capture_output=True)

def resume_vms():
    subprocess.run(["pkill", "-CONT", "-f", "lesson-36/lab/chr-"], capture_output=True)
    time.sleep(0.5)

def drop_ssh_mux():
    for p in glob.glob("/tmp/eca_l36_mux_*"):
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
        "-o", "ControlMaster=auto", "-o", "ControlPath=/tmp/eca_l36_mux_%p_%r", "-o", "ControlPersist=10m",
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
        if "sent=" in low or not any(k in low for k in ("permission denied", "connection refused", "connection reset", "connection closed", "timed out", "timeout")):
            return out
        drop_ssh_mux()
        time.sleep(1.5 * (attempt + 1))
    return out

def normalize_nics(c, name):
    cfg = NODES[name]
    want = [("ether1", cfg["mgmt_mac"])]
    for i, (_, _, _, mac) in enumerate(cfg["links"], start=2):
        want.append((f"ether{i}", mac))
    time.sleep(0.5)
    c.cmd("", timeout=5)
    for i, (_, mac) in enumerate(want, start=1):
        c.cmd(f'/interface/ethernet/set [find where mac-address="{mac}"] name=tmp{i}', timeout=10)
        time.sleep(0.15)
    for i, (eth, mac) in enumerate(want, start=1):
        c.cmd(f'/interface/ethernet/set [find where name="tmp{i}"] name={eth}', timeout=10)
        time.sleep(0.15)
    c.cmd('/ip/dhcp-client/set [find] interface=ether1 add-default-route=no disabled=no', timeout=10)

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
    # name: (loopback/router-id, [(iface, address, comment)], lan address)
    "r1": ("10.255.36.1", [("ether2", "10.36.12.1/30", "To-r2"), ("ether3", "10.36.13.1/30", "To-r3")], "192.168.36.1/24"),
    "r2": ("10.255.36.2", [("ether2", "10.36.12.2/30", "To-r1"), ("ether3", "10.36.23.1/30", "To-r3")], "192.168.37.1/24"),
    "r3": ("10.255.36.3", [("ether2", "10.36.13.2/30", "To-r1"), ("ether3", "10.36.23.2/30", "To-r2")], "192.168.38.1/24"),
}

def clear_ospf(node):
    for c in [
        "/routing/ospf/interface-template/remove [find]",
        "/routing/ospf/area/remove [find]",
        "/routing/ospf/instance/remove [find]",
    ]:
        ssh_run(node, c)

def configure_base_topology():
    """Idempotent baseline: link, loopback and LAN addresses only; no OSPF, no static routes."""
    resume_vms()
    drop_ssh_mux()
    for name, (lo, links, lan) in ROUTERS.items():
        clear_ospf(name)
        cmds = [
            "/ip/firewall/filter/remove [find where dynamic=no]",
            "/ip/route/remove [find where static]",
            "/ip/address/remove [find where interface!=ether1 and dynamic=no]",
            "/interface/bridge/remove [find where dynamic=no]",
            "/interface/ethernet/enable [find]",
            '/interface/bridge/add name=lo comment="Loopback-Router-ID"',
            f'/ip/address/add address={lo}/32 interface=lo comment="Loopback"',
        ]
        for iface, addr, comment in links:
            cmds.append(f'/interface/ethernet/set [find default-name={iface}] disabled=no comment="{comment}"')
            cmds.append(f'/ip/address/add address={addr} interface={iface} comment="{comment}"')
        cmds.append('/interface/ethernet/set [find default-name=ether4] disabled=no comment="LAN"')
        cmds.append(f'/ip/address/add address={lan} interface=ether4 comment="LAN"')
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
            if n not in identity or any(e in identity.lower() for e in ("timeout", "refused", "denied")):
                failed = True
        sys.exit(1 if failed else 0)
    boot_all(fresh=True)
