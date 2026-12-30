#!/usr/bin/env python3
"""Lesson 27 (Stage 6 Lesson 2) lab: 3-CHR QEMU Production Input & Forward Chains with Address Lists
on RouterOS CHR 7.25.3.
"""
import concurrent.futures as cf, os, re, socket, subprocess, time

D = "/workspace/mikrotik-chr-course/lesson-27"
LAB = f"{D}/lab"
BASE_IMG = "/workspace/mikrotik-chr-course/lesson-06/lab/chr-7.25.3.img"
PW = "CorelsLab2026!"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")

NODES = {
    "wan-host": {
        "disk": f"{LAB}/chr-wan-host.qcow2",
        "ssh": 2741, "www": 8271, "ser": 4671,
        "mgmt_mac": "52:54:00:27:01:01",
        "links": [
            ("wan_link", 27201, 27202, "52:54:00:27:01:02"),
        ],
    },
    "edge-fw": {
        "disk": f"{LAB}/chr-edge-fw.qcow2",
        "ssh": 2742, "www": 8272, "ser": 4672,
        "mgmt_mac": "52:54:00:27:02:01",
        "links": [
            ("wan_link", 27202, 27201, "52:54:00:27:02:02"),
            ("lan_link", 27203, 27204, "52:54:00:27:02:03"),
        ],
    },
    "lan-client": {
        "disk": f"{LAB}/chr-lan-client.qcow2",
        "ssh": 2743, "www": 8273, "ser": 4673,
        "mgmt_mac": "52:54:00:27:03:01",
        "links": [
            ("lan_link", 27204, 27203, "52:54:00:27:03:02"),
        ],
    },
}

def clean(s):
    return ANSI_RE.sub("", s)

def kill_vms():
    subprocess.run(["pkill", "-9", "-f", "lesson-27/lab/chr-"], capture_output=True)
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

def ssh_run(name, command, timeout=25):
    _ensure_askpass()
    port = NODES[name]["ssh"]
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ASKPASS_PATH, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    out = ""
    for attempt in range(6):
        res = subprocess.run(
            [
                "ssh",
                "-o", "StrictHostKeyChecking=no",
                "-o", "UserKnownHostsFile=/dev/null",
                "-o", "LogLevel=ERROR",
                "-o", "ConnectTimeout=10",
                "-o", "NumberOfPasswordPrompts=1",
                "-o", "ControlMaster=auto",
                "-o", "ControlPath=/tmp/eca_l27_mux_%p",
                "-o", "ControlPersist=10m",
                "-p", str(port),
                "admin+ct@127.0.0.1",
                command,
            ],
            capture_output=True, text=True, env=env, timeout=timeout
        )
        out = clean(res.stdout + res.stderr).strip()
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

def configure_base_topology():
    for c in [
        "/interface/bridge/add name=bridge-ext",
        "/ip/address/add address=203.0.113.1/30 interface=ether2",
        "/ip/address/add address=198.51.100.80/32 interface=bridge-ext",
        "/ip/address/add address=198.51.100.99/32 interface=bridge-ext",
        "/ip/route/add dst-address=10.60.10.0/24 gateway=203.0.113.2",
        "/ip/dns/set allow-remote-requests=yes",
    ]:
        ssh_run("wan-host", c)

    for c in [
        "/ip/address/add address=203.0.113.2/30 interface=ether2",
        "/ip/address/add address=10.60.10.1/24 interface=ether3",
        "/ip/route/add dst-address=198.51.100.0/24 gateway=203.0.113.1",
        '/ip/firewall/nat/add chain=srcnat out-interface=ether2 action=masquerade comment="LAN-to-WAN-NAT"',
        "/ip/dns/set allow-remote-requests=yes servers=203.0.113.1",
    ]:
        ssh_run("edge-fw", c)

    for c in [
        '/ip/address/add address=10.60.10.10/24 interface=ether2 comment="Admin-Workstation"',
        '/ip/address/add address=10.60.10.50/24 interface=ether2 comment="Regular-LAN-User"',
        "/ip/route/add dst-address=198.51.100.0/24 gateway=10.60.10.1",
        "/ip/route/add dst-address=203.0.113.0/30 gateway=10.60.10.1",
    ]:
        ssh_run("lan-client", c)

def boot_and_configure(fresh=True):
    kill_vms()
    for n in NODES:
        boot_one(n, fresh=fresh)
    with cf.ThreadPoolExecutor(max_workers=3) as ex:
        futs = {ex.submit(first_login, n): n for n in NODES}
        clients = {}
        for f in cf.as_completed(futs):
            clients[futs[f]] = f.result()
    for c in clients.values():
        c.close()
    for n in NODES:
        for _ in range(15):
            out = ssh_run(n, "/system/identity/print", timeout=10)
            if n in out:
                print(f"SSH OK: {n}", flush=True)
                break
            time.sleep(1.0)
    configure_base_topology()
    print("[LAB27] All 3 CHR routers booted & base topology ready.", flush=True)

if __name__ == "__main__":
    boot_and_configure(fresh=True)
