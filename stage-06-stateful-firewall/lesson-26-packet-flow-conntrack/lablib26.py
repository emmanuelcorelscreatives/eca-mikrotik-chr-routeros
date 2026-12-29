#!/usr/bin/env python3
"""Lesson 26 (Stage 6 Opener) lab: 3-CHR QEMU RouterOS Packet Flow & Stateful Connection Tracking
on RouterOS CHR 7.25.3.

Topology:
  wan-host     ether1 -> QEMU mgmt (SSH 2641, WWW 8261, SER 4661)
               ether2 <-> edge-fw ether2   (WAN transit: 203.0.113.1/30 <-> 203.0.113.2/30)
               bridge-ext:                 198.51.100.80/32 (external HTTP/80 + ICMP + DNS/53)
  edge-fw      ether1 -> QEMU mgmt (SSH 2642, WWW 8262, SER 4662)
               ether2 <-> wan-host ether2  (WAN: 203.0.113.2/30)
               ether3 <-> lan-client ether2 (LAN: 10.60.10.1/24)
  lan-client   ether1 -> QEMU mgmt (SSH 2643, WWW 8263, SER 4663)
               ether2 <-> edge-fw ether3   (LAN host: 10.60.10.10/24, gw 10.60.10.1)
"""
import concurrent.futures as cf, os, re, socket, subprocess, time

D = "/workspace/mikrotik-chr-course/lesson-26"
LAB = f"{D}/lab"
BASE_IMG = "/workspace/mikrotik-chr-course/lesson-06/lab/chr-7.25.3.img"
PW = "CorelsLab2026!"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")

NODES = {
    "wan-host": {
        "disk": f"{LAB}/chr-wan-host.qcow2",
        "ssh": 2641, "www": 8261, "ser": 4661,
        "mgmt_mac": "52:54:00:26:01:01",
        "links": [
            ("wan_link", 26201, 26202, "52:54:00:26:01:02"),
        ],
    },
    "edge-fw": {
        "disk": f"{LAB}/chr-edge-fw.qcow2",
        "ssh": 2642, "www": 8262, "ser": 4662,
        "mgmt_mac": "52:54:00:26:02:01",
        "links": [
            ("wan_link", 26202, 26201, "52:54:00:26:02:02"),
            ("lan_link", 26203, 26204, "52:54:00:26:02:03"),
        ],
    },
    "lan-client": {
        "disk": f"{LAB}/chr-lan-client.qcow2",
        "ssh": 2643, "www": 8263, "ser": 4663,
        "mgmt_mac": "52:54:00:26:03:01",
        "links": [
            ("lan_link", 26204, 26203, "52:54:00:26:03:02"),
        ],
    },
}

def clean(s):
    return ANSI_RE.sub("", s)

def kill_vms():
    subprocess.run(["pkill", "-9", "-f", "lesson-26/lab/chr-"], capture_output=True)
    time.sleep(1.0)

def boot_one(name, fresh=True):
    cfg = NODES[name]
    disk = cfg["disk"]
    if fresh or not os.path.exists(disk):
        if os.path.exists(disk):
            os.remove(disk)
        subprocess.run(
            ["qemu-img", "create", "-f", "qcow2", "-b", BASE_IMG, "-F", "raw", disk],
            check=True, capture_output=True
        )
    args = [
        "qemu-system-x86_64", "-cpu", "qemu64", "-m", "256", "-smp", "1", "-nographic",
        "-drive", f"file={disk},format=qcow2,if=virtio",
        "-netdev", f"user,id=mgmt,hostfwd=tcp:127.0.0.1:{cfg['ssh']}-:22,hostfwd=tcp:127.0.0.1:{cfg['www']}-:80",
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
                c = self.s.recv(4096)
                if c:
                    buf += c.decode("utf-8", errors="ignore")
                    if any(p.lower() in buf.lower() for p in pats):
                        time.sleep(0.20)
                        try:
                            buf += self.s.recv(4096).decode("utf-8", errors="ignore")
                        except socket.timeout:
                            pass
                        return clean(buf)
            except socket.timeout:
                pass
        return clean(buf)

    def send(self, txt):
        self.s.sendall(txt.encode("utf-8"))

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

def ssh_cmd(name, command, timeout=25):
    _ensure_askpass()
    port = NODES[name]["ssh"]
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ASKPASS_PATH, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    out = ""
    for attempt in range(8):
        res = subprocess.run(
            [
                "ssh",
                "-o", "StrictHostKeyChecking=no",
                "-o", "UserKnownHostsFile=/dev/null",
                "-o", "LogLevel=ERROR",
                "-o", "ConnectTimeout=10",
                "-o", "NumberOfPasswordPrompts=1",
                "-o", "ControlMaster=auto",
                "-o", "ControlPath=/tmp/eca_l26_mux_%p",
                "-o", "ControlPersist=10m",
                "-p", str(port),
                "admin+ct@127.0.0.1",
                command,
            ],
            capture_output=True, text=True, env=env, timeout=timeout
        )
        out = clean(res.stdout + res.stderr)
        if not any(k in out.lower() for k in ("permission denied", "connection refused", "connection reset", "connection closed")):
            return out
        time.sleep(1.0 * (attempt + 1))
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
    c.cmd("/ip/service/set www disabled=no port=80", timeout=10)
    c.cmd("/ip/service/set ssh disabled=no port=22", timeout=10)
    print(f"READY: {name}", flush=True)
    return c

def boot_all(fresh=True):
    kill_vms()
    for name in NODES:
        boot_one(name, fresh=fresh)
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(first_login, name): name for name in NODES}
        clients = {}
        for f in cf.as_completed(futs):
            name = futs[f]
            clients[name] = f.result()
    for c in clients.values():
        c.close()
    for name in NODES:
        for _ in range(15):
            try:
                out = ssh_cmd(name, "/system/identity/print", timeout=10)
                if name in out:
                    print(f"SSH OK: {name}", flush=True)
                    break
            except Exception:
                pass
            time.sleep(1.0)

def apply_cmds(name, cmds):
    out_all = []
    for line in cmds:
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        r = ssh_cmd(name, line, timeout=20)
        out_all.append(f"$ {line}\n{r}")
    return "\n".join(out_all)
