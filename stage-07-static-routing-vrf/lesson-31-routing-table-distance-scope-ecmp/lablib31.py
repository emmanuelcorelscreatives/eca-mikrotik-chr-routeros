#!/usr/bin/env python3
"""Lesson 31 (Stage 7 opener) lab: 3-CHR QEMU Routing Table Anatomy
(Administrative Distance, Scope & target-scope, ECMP) on RouterOS CHR 7.25.3.

Topology (socket/UDP L2 links):
  gw-a  ether2 10.31.12.2/30 <----> ether2 10.31.12.1/30  core-rtr  ether3 10.31.13.1/30 <----> ether2 10.31.13.2/30  gw-b
  gw-a  bridge-svc 198.51.100.10/24 (simulated remote service, same anycast address on both gateways)
  gw-b  bridge-svc 198.51.100.10/24
  core-rtr bridge-lan 10.31.0.1/24 (LAN side)

Ports (new, non-conflicting): SSH 3051-3053, WWW 8311-8313, SSL 8351-8353, Serial 4711-4713, UDP 30301-30304.
"""
import concurrent.futures as cf, os, re, socket, subprocess, time

D = "/workspace/mikrotik-chr-course/lesson-31"
LAB = f"{D}/lab"
BASE_IMG = "/workspace/mikrotik-chr-course/lesson-06/lab/chr-7.25.3.img"
PW = "CorelsLab2026!"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")

NODES = {
    "gw-a": {
        "disk": f"{LAB}/chr-gw-a.qcow2",
        "ssh": 3051, "www": 8311, "ssl": 8351, "ser": 4711,
        "mgmt_mac": "52:54:00:31:01:01",
        "links": [("link_a", 30301, 30302, "52:54:00:31:01:02")],
    },
    "core-rtr": {
        "disk": f"{LAB}/chr-core-rtr.qcow2",
        "ssh": 3052, "www": 8312, "ssl": 8352, "ser": 4712,
        "mgmt_mac": "52:54:00:31:02:01",
        "links": [
            ("link_a", 30302, 30301, "52:54:00:31:02:02"),
            ("link_b", 30303, 30304, "52:54:00:31:02:03"),
        ],
    },
    "gw-b": {
        "disk": f"{LAB}/chr-gw-b.qcow2",
        "ssh": 3053, "www": 8313, "ssl": 8353, "ser": 4713,
        "mgmt_mac": "52:54:00:31:03:01",
        "links": [("link_b", 30304, 30303, "52:54:00:31:03:02")],
    },
}

def clean(s):
    return ANSI_RE.sub("", s)

def kill_vms():
    subprocess.run(["pkill", "-9", "-f", "lesson-31/lab/chr-"], capture_output=True)
    time.sleep(1.0)

def boot_one(name, fresh=True):
    cfg = NODES[name]
    disk = cfg["disk"]
    if fresh or not os.path.exists(disk):
        if os.path.exists(disk):
            os.remove(disk)
        subprocess.run(["qemu-img", "create", "-f", "qcow2", "-b", BASE_IMG, "-F", "raw", disk],
                       check=True, capture_output=True)
    args = [
        "qemu-system-x86_64", "-cpu", "qemu64", "-m", "256", "-smp", "1", "-nographic",
        "-drive", f"file={disk},format=qcow2,if=virtio",
        "-netdev", f"user,id=mgmt,hostfwd=tcp:127.0.0.1:{cfg['ssh']}-:22,hostfwd=tcp:127.0.0.1:{cfg['www']}-:80,hostfwd=tcp:127.0.0.1:{cfg['ssl']}-:443",
        "-device", f"e1000,netdev=mgmt,mac={cfg['mgmt_mac']},addr=0x4,romfile=",
    ]
    for idx, (lid, lport, rport, mac) in enumerate(cfg["links"], start=5):
        args += [
            "-netdev", f"socket,id={lid},udp=127.0.0.1:{rport},localaddr=127.0.0.1:{lport}",
            "-device", f"e1000,netdev={lid},mac={mac},addr=0x{idx:x},romfile=",
        ]
    args += ["-serial", f"tcp:127.0.0.1:{cfg['ser']},server=on,wait=off"]
    errf = open(f"{LAB}/qemu_{name}.err", "w")
    subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=errf, start_new_session=True)

class SerialClient:
    def __init__(self, port):
        self.s = socket.create_connection(("127.0.0.1", port), timeout=15)
        self.s.settimeout(0.25)

    def wait_for(self, pats, timeout=30.0):
        end = time.time() + timeout
        buf = ""
        while time.time() < end:
            try:
                data = self.s.recv(4096)
                if data:
                    buf += data.decode("utf-8", errors="ignore")
                    cb = clean(buf).lower()
                    for p in pats:
                        if p.lower() in cb:
                            return clean(buf)
            except socket.timeout:
                pass
            except Exception:
                break
        return clean(buf)

    def send(self, text):
        self.s.sendall(text.encode("utf-8"))

    def cmd(self, line, timeout=20.0):
        self.send(line + "\r")
        return self.wait_for(["] >"], timeout=timeout)

    def close(self):
        try: self.s.close()
        except Exception: pass

ASKPASS_PATH = f"{LAB}/.askpass.sh"
def _ensure_askpass():
    if not os.path.exists(ASKPASS_PATH):
        with open(ASKPASS_PATH, "w") as f:
            f.write(f"#!/bin/sh\necho '{PW}'\n")
        os.chmod(ASKPASS_PATH, 0o700)

def wait_ssh_banner(name, timeout=120):
    """Bounded wait until the forwarded SSH port returns an SSH banner."""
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

def ssh_run(name, command, user="admin+ct", timeout=25):
    _ensure_askpass()
    port = NODES[name]["ssh"]
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ASKPASS_PATH, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    cmd = [
        "ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
        "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=10", "-o", "NumberOfPasswordPrompts=1",
        "-o", "ControlMaster=auto", "-o", f"ControlPath=/tmp/eca_l31_mux_%p_%r", "-o", "ControlPersist=10m",
        "-p", str(port), f"{user}@127.0.0.1", command,
    ]
    out = ""
    for attempt in range(5):
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, env=env, timeout=timeout)
            out = clean(res.stdout + res.stderr).strip()
        except subprocess.TimeoutExpired:
            out = "TIMEOUT"
        if not any(k in out.lower() for k in ("permission denied", "connection refused", "connection reset", "connection closed", "timed out", "timeout")):
            return out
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
    c.cmd('/ip/dhcp-client/set [find] interface=ether1', timeout=10)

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

def configure_base_topology():
    # gw-a: transit 10.31.12.2/30 on ether2, simulated remote service 198.51.100.10 on bridge-svc
    for c in [
        "/interface/bridge/add name=bridge-svc",
        '/ip/address/add address=10.31.12.2/30 interface=ether2 comment="Transit-to-core-rtr"',
        '/ip/address/add address=198.51.100.10/24 interface=bridge-svc comment="Simulated-Remote-Service"',
        "/ip/route/add dst-address=10.31.0.0/24 gateway=10.31.12.1",
    ]:
        print("[gw-a]", c, "->", ssh_run("gw-a", c)[:120], flush=True)
    # core-rtr: LAN bridge 10.31.0.1/24, ether2 to gw-a, ether3 to gw-b. No routes to remote nets yet.
    for c in [
        "/interface/bridge/add name=bridge-lan",
        '/ip/address/add address=10.31.0.1/24 interface=bridge-lan comment="LAN"',
        '/ip/address/add address=10.31.12.1/30 interface=ether2 comment="Transit-A-to-gw-a"',
        '/ip/address/add address=10.31.13.1/30 interface=ether3 comment="Transit-B-to-gw-b"',
    ]:
        print("[core-rtr]", c, "->", ssh_run("core-rtr", c)[:120], flush=True)
    # gw-b: transit 10.31.13.2/30 on ether2, same simulated remote service
    for c in [
        "/interface/bridge/add name=bridge-svc",
        '/ip/address/add address=10.31.13.2/30 interface=ether2 comment="Transit-to-core-rtr"',
        '/ip/address/add address=198.51.100.10/24 interface=bridge-svc comment="Simulated-Remote-Service"',
        "/ip/route/add dst-address=10.31.0.0/24 gateway=10.31.13.1",
    ]:
        print("[gw-b]", c, "->", ssh_run("gw-b", c)[:120], flush=True)

def boot_all(fresh=True):
    kill_vms()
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
    boot_all(fresh=True)
