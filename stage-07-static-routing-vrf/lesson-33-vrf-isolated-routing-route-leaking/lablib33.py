#!/usr/bin/env python3
"""Lesson 33 (Stage 7) lab: 3-CHR QEMU RouterOS v7 VRF (Isolated Routing Tables,
Cross-VRF Route Leaking & Management VRF) on RouterOS CHR 7.25.3.

Topology (socket/UDP L2 links):
  cust-a (Tenant A) ether2 10.33.12.2/30 <---> ether2 10.33.12.1/30 pe-rtr ether3 10.33.13.1/30 <---> ether2 10.33.13.2/30 cust-b (Tenant B)
  cust-a bridge-lan-a   192.168.100.1/24 (Overlapping Tenant A LAN)
  cust-b bridge-lan-b   192.168.100.1/24 (Overlapping Tenant B LAN — identical RFC1918 prefix!)
  cust-b bridge-shared  10.33.200.1/24   (Partner/Shared Service in vrf-beta for controlled route leaking)
  pe-rtr bridge-oob     10.33.250.1/24   (Dedicated out-of-band management interface for vrf-mgmt)

Ports (non-conflicting with L31/L32): SSH 3071-3073, WWW 8331-8333, SSL 8371-8373, Serial 4731-4733, UDP 30331-30334.
"""
import concurrent.futures as cf, os, re, socket, subprocess, time

D = "/workspace/mikrotik-chr-course/lesson-33"
LAB = f"{D}/lab"
BASE_IMG = "/workspace/mikrotik-chr-course/lesson-06/lab/chr-7.25.3.img"
PW = "CorelsLab2026!"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")

NODES = {
    "cust-a": {
        "disk": f"{LAB}/chr-cust-a.qcow2",
        "ssh": 3071, "www": 8331, "ssl": 8371, "ser": 4731,
        "mgmt_mac": "52:54:00:33:01:01",
        "links": [("link_a", 30331, 30332, "52:54:00:33:01:02")],
    },
    "pe-rtr": {
        "disk": f"{LAB}/chr-pe-rtr.qcow2",
        "ssh": 3072, "www": 8332, "ssl": 8372, "ser": 4732,
        "mgmt_mac": "52:54:00:33:02:01",
        "links": [
            ("link_a", 30332, 30331, "52:54:00:33:02:02"),
            ("link_b", 30333, 30334, "52:54:00:33:02:03"),
        ],
    },
    "cust-b": {
        "disk": f"{LAB}/chr-cust-b.qcow2",
        "ssh": 3073, "www": 8333, "ssl": 8373, "ser": 4733,
        "mgmt_mac": "52:54:00:33:03:01",
        "links": [("link_b", 30334, 30333, "52:54:00:33:03:02")],
    },
}

def clean(s):
    return ANSI_RE.sub("", s)

def kill_vms():
    subprocess.run(["pkill", "-9", "-f", "lesson-33/lab/chr-"], capture_output=True)
    time.sleep(1.0)

def pause_vms():
    subprocess.run(["pkill", "-STOP", "-f", "lesson-33/lab/chr-"], capture_output=True)

def resume_vms():
    subprocess.run(["pkill", "-CONT", "-f", "lesson-33/lab/chr-"], capture_output=True)

def boot_one(name, fresh=True):
    os.makedirs(LAB, exist_ok=True)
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

def ssh_run(name, command, user="admin+ct", timeout=25):
    _ensure_askpass()
    port = NODES[name]["ssh"]
    env = os.environ.copy()
    env.update({"SSH_ASKPASS": ASKPASS_PATH, "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"})
    cmd = [
        "ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
        "-o", "LogLevel=ERROR", "-o", "ConnectTimeout=10", "-o", "NumberOfPasswordPrompts=1",
        "-o", "ControlMaster=auto", "-o", f"ControlPath=/tmp/eca_l33_mux_%p_%r", "-o", "ControlPersist=10m",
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
    c.cmd('/ip/dhcp-client/set [find] interface=ether1 default-route-distance=250', timeout=10)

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
    # cust-a (Tenant A)
    for c in [
        "/interface/bridge/add name=bridge-lan-a",
        '/ip/address/add address=10.33.12.2/30 interface=ether2 comment="Tenant-A-Transit"',
        '/ip/address/add address=192.168.100.1/24 interface=bridge-lan-a comment="Tenant-A-Overlapping-LAN"',
        "/ip/route/add dst-address=0.0.0.0/0 gateway=10.33.12.1",
        '/ip/firewall/filter/add chain=input dst-address=192.168.100.1 protocol=icmp action=passthrough comment="TENANT-A-LAN-HITS"',
    ]:
        print("[cust-a]", c, "->", ssh_run("cust-a", c)[:120], flush=True)
    # pe-rtr (Provider Edge / Core VRF Router)
    for c in [
        "/interface/bridge/add name=bridge-oob",
        '/ip/address/add address=10.33.12.1/30 interface=ether2 comment="PE-to-Tenant-A"',
        '/ip/address/add address=10.33.13.1/30 interface=ether3 comment="PE-to-Tenant-B"',
        '/ip/address/add address=10.33.250.1/24 interface=bridge-oob comment="OOB-Management"',
    ]:
        print("[pe-rtr]", c, "->", ssh_run("pe-rtr", c)[:120], flush=True)
    # cust-b (Tenant B)
    for c in [
        "/interface/bridge/add name=bridge-lan-b",
        "/interface/bridge/add name=bridge-shared",
        '/ip/address/add address=10.33.13.2/30 interface=ether2 comment="Tenant-B-Transit"',
        '/ip/address/add address=192.168.100.1/24 interface=bridge-lan-b comment="Tenant-B-Overlapping-LAN"',
        '/ip/address/add address=10.33.200.1/24 interface=bridge-shared comment="Shared-Partner-Service"',
        "/ip/route/add dst-address=0.0.0.0/0 gateway=10.33.13.1",
        '/ip/firewall/filter/add chain=input dst-address=192.168.100.1 protocol=icmp action=passthrough comment="TENANT-B-LAN-HITS"',
        '/ip/firewall/filter/add chain=input dst-address=10.33.200.1 protocol=icmp action=passthrough comment="SHARED-SVC-HITS"',
    ]:
        print("[cust-b]", c, "->", ssh_run("cust-b", c)[:120], flush=True)

def reset_pe_to_base():
    """Idempotent cleanup of pe-rtr VRF/route/service state back to base topology."""
    for c in [
        '/ip/route/remove [find where static]',
        '/ip/vrf/remove [find where name!=main]',
        '/routing/rule/remove [find]',
        '/ip/firewall/filter/reset-counters [find]',
    ]:
        ssh_run("pe-rtr", c)
    ssh_run("cust-a", "/ip/firewall/filter/reset-counters [find]")
    ssh_run("cust-b", "/ip/firewall/filter/reset-counters [find]")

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
