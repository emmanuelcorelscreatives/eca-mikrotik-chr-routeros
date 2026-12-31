#!/usr/bin/env python3
"""Lesson 34 (Stage 7) lab: 3-CHR QEMU RouterOS v7 Dual-WAN Failover with
Recursive Routes & Netwatch on RouterOS CHR 7.25.3.

Topology (socket/UDP L2 links):
  isp-a  ether2 10.34.10.1/30 <---> ether2 10.34.10.2/30 edge-rtr ether3 10.34.20.2/30 <---> ether2 10.34.20.1/30 isp-b
  edge-rtr bridge-lan      192.168.34.1/24   (Office LAN gateway)
  isp-a    bridge-canary-a 203.0.113.1/32    (Recursive Canary A — pinned via ISP-A)
  isp-a    bridge-nw-a     203.0.113.11/32   (Netwatch Probe A — pinned via ISP-A)
  isp-a    bridge-inet-a   198.51.100.10/32  (Shared Internet target reachable via ISP-A)
  isp-b    bridge-canary-b 203.0.113.2/32    (Recursive Canary B — pinned via ISP-B)
  isp-b    bridge-nw-b     203.0.113.22/32   (Netwatch Probe B — pinned via ISP-B)
  isp-b    bridge-inet-b   198.51.100.10/32  (Shared Internet target reachable via ISP-B)

Ports (non-conflicting with L31/L32/L33):
  SSH 3081-3083, WWW 8341-8343, SSL 8381-8383, Serial 4741-4743, UDP 30341-30344.
"""
import concurrent.futures as cf, glob, os, re, socket, subprocess, time

D = "/workspace/mikrotik-chr-course/lesson-34"
LAB = f"{D}/lab"
BASE_IMG = "/workspace/mikrotik-chr-course/lesson-06/lab/chr-7.25.3.img"
PW = "CorelsLab2026!"
ANSI_RE = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b[A-Za-z]|\r")
ASKPASS_PATH = f"{LAB}/.askpass.sh"

NODES = {
    "isp-a": {
        "disk": f"{LAB}/chr-isp-a.qcow2",
        "ssh": 3081, "www": 8341, "ssl": 8381, "ser": 4741,
        "mgmt_mac": "52:54:00:34:01:01",
        "links": [("link_a", 30341, 30342, "52:54:00:34:01:02")],
    },
    "edge-rtr": {
        "disk": f"{LAB}/chr-edge-rtr.qcow2",
        "ssh": 3082, "www": 8342, "ssl": 8382, "ser": 4742,
        "mgmt_mac": "52:54:00:34:02:01",
        "links": [
            ("link_a", 30342, 30341, "52:54:00:34:02:02"),
            ("link_b", 30343, 30344, "52:54:00:34:02:03"),
        ],
    },
    "isp-b": {
        "disk": f"{LAB}/chr-isp-b.qcow2",
        "ssh": 3083, "www": 8343, "ssl": 8383, "ser": 4743,
        "mgmt_mac": "52:54:00:34:03:01",
        "links": [("link_b", 30344, 30343, "52:54:00:34:03:02")],
    },
}

def clean(s):
    return ANSI_RE.sub("", s)

def kill_vms():
    subprocess.run(["pkill", "-9", "-f", "lesson-34/lab/chr-"], capture_output=True)
    time.sleep(1.0)

def pause_vms():
    subprocess.run(["pkill", "-STOP", "-f", "lesson-34/lab/chr-"], capture_output=True)

def resume_vms():
    subprocess.run(["pkill", "-CONT", "-f", "lesson-34/lab/chr-"], capture_output=True)

def drop_ssh_mux():
    for pattern in ("/tmp/eca_l34_mux_*", f"{D}/captures/mux/*"):
        for p in glob.glob(pattern):
            try:
                os.remove(p)
            except OSError:
                pass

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
        "-o", "ControlMaster=auto", "-o", "ControlPath=/tmp/eca_l34_mux_%p_%r", "-o", "ControlPersist=10m",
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

def configure_base_topology():
    """Idempotent baseline config for isp-a, edge-rtr, isp-b."""
    resume_vms()
    drop_ssh_mux()
    # ISP-A
    for c in [
        "/ip/firewall/filter/remove [find]",
        "/ip/route/remove [find where static]",
        "/ip/address/remove [find where interface!=ether1]",
        "/interface/bridge/remove [find]",
        '/interface/ethernet/set [find default-name=ether2] disabled=no comment="To-Edge-WAN1"',
        '/ip/address/add address=10.34.10.1/30 interface=ether2 comment="ISP-A-WAN1-GW"',
        "/interface/bridge/add name=bridge-canary-a",
        '/ip/address/add address=203.0.113.1/32 interface=bridge-canary-a comment="Recursive-Canary-A"',
        "/interface/bridge/add name=bridge-nw-a",
        '/ip/address/add address=203.0.113.11/32 interface=bridge-nw-a comment="Netwatch-Probe-A"',
        "/interface/bridge/add name=bridge-inet-a",
        '/ip/address/add address=198.51.100.10/32 interface=bridge-inet-a comment="Internet-App-Via-ISP-A"',
        '/ip/route/add dst-address=192.168.34.0/24 gateway=10.34.10.2 comment="Return-To-Office-LAN"',
        # Disabled upstream brownout simulation rules (ether2 10.34.10.1 stays UP & pingable!)
        '/ip/firewall/filter/add chain=input in-interface=ether2 dst-address=203.0.113.1 action=drop disabled=yes comment="sim-isp-a-outage"',
        '/ip/firewall/filter/add chain=input in-interface=ether2 dst-address=203.0.113.11 action=drop disabled=yes comment="sim-isp-a-outage"',
        '/ip/firewall/filter/add chain=input in-interface=ether2 dst-address=198.51.100.10 action=drop disabled=yes comment="sim-isp-a-outage"',
        '/ip/firewall/filter/add chain=input in-interface=ether2 dst-address=198.51.100.10 protocol=icmp action=passthrough comment="ISP-A-APP-HITS"',
    ]:
        ssh_run("isp-a", c)
    # ISP-B
    for c in [
        "/ip/firewall/filter/remove [find]",
        "/ip/route/remove [find where static]",
        "/ip/address/remove [find where interface!=ether1]",
        "/interface/bridge/remove [find]",
        '/interface/ethernet/set [find default-name=ether2] disabled=no comment="To-Edge-WAN2"',
        '/ip/address/add address=10.34.20.1/30 interface=ether2 comment="ISP-B-WAN2-GW"',
        "/interface/bridge/add name=bridge-canary-b",
        '/ip/address/add address=203.0.113.2/32 interface=bridge-canary-b comment="Recursive-Canary-B"',
        "/interface/bridge/add name=bridge-nw-b",
        '/ip/address/add address=203.0.113.22/32 interface=bridge-nw-b comment="Netwatch-Probe-B"',
        "/interface/bridge/add name=bridge-inet-b",
        '/ip/address/add address=198.51.100.10/32 interface=bridge-inet-b comment="Internet-App-Via-ISP-B"',
        '/ip/route/add dst-address=192.168.34.0/24 gateway=10.34.20.2 comment="Return-To-Office-LAN"',
        '/ip/firewall/filter/add chain=input in-interface=ether2 dst-address=198.51.100.10 protocol=icmp action=passthrough comment="ISP-B-APP-HITS"',
    ]:
        ssh_run("isp-b", c)
    # EDGE-RTR
    for c in [
        "/ip/dhcp-client/set [find interface=ether1] add-default-route=no",
        "/tool/netwatch/remove [find]",
        "/ip/route/remove [find where static]",
        "/ip/address/remove [find where interface!=ether1]",
        "/interface/bridge/remove [find]",
        '/interface/ethernet/set [find default-name=ether2] disabled=no comment="WAN1-ISP-A"',
        '/interface/ethernet/set [find default-name=ether3] disabled=no comment="WAN2-ISP-B"',
        '/ip/address/add address=10.34.10.2/30 interface=ether2 comment="WAN1-ISP-A"',
        '/ip/address/add address=10.34.20.2/30 interface=ether3 comment="WAN2-ISP-B"',
        "/interface/bridge/add name=bridge-lan",
        '/ip/address/add address=192.168.34.1/24 interface=bridge-lan comment="Office-LAN-GW"',
    ]:
        ssh_run("edge-rtr", c)

def reset_to_base():
    """Fast idempotent reset of edge-rtr routes/netwatch and isp-a outage rules."""
    resume_vms()
    drop_ssh_mux()
    ssh_run("isp-a", '/ip/firewall/filter/disable [find where comment="sim-isp-a-outage"]')
    ssh_run("isp-a", "/ip/firewall/filter/reset-counters [find]")
    ssh_run("isp-b", "/ip/firewall/filter/reset-counters [find]")
    for c in [
        "/tool/netwatch/remove [find]",
        "/ip/route/remove [find where static]",
    ]:
        ssh_run("edge-rtr", c)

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
    boot_all(fresh=True)
