#!/usr/bin/env python3
"""Capture 100% real ground-truth outputs for Lesson 30 (Stage 6 Finale)."""
import os, subprocess, time
from lablib30 import boot_all, ssh_run, scp_to, scp_from, D, LAB

GT_PATH = f"{D}/ground_truth_outputs.txt"
KEY_DIR = f"{LAB}/keys"
os.makedirs(KEY_DIR, exist_ok=True)
KEY_PRIV = f"{KEY_DIR}/corels_ops_ed25519"
KEY_PUB = f"{KEY_PRIV}.pub"
CA_LOCAL = f"{KEY_DIR}/eca-root-ca.crt"

lines = []
def log(title, cmd, out):
    block = f"=== {title} ===\n$ {cmd}\n{out}\n"
    lines.append(block)
    print(f"[GT] {title} ({len(out)} chars)", flush=True)

boot_all(fresh=True)

# 1. FAILURE-FIRST: Default exposed router state
for title, node, cmd in [
    ("01_version", "edge-fw", "/system/resource/print"),
    ("02_default_services", "edge-fw", "/ip/service/print"),
    ("03_default_neighbors_from_wan", "wan-host", "/ip/neighbor/print"),
    ("04_default_mac_server", "edge-fw", "/tool/mac-server/print; /tool/mac-server/mac-winbox/print; /tool/mac-server/ping/print"),
    ("05_default_users_ssh", "edge-fw", "/user/print; /ip/ssh/print"),
    ("06_wan_http_probe_open", "wan-host", '/tool/fetch url="http://203.0.113.2/" output=none'),
]:
    log(title, f"[{node}] {cmd}", ssh_run(node, cmd))

# 2. DISABLE UNUSED SERVICES & RESTRICT AVAILABLE-FROM
for title, node, cmd in [
    ("07_disable_legacy_services", "edge-fw",
     '/ip/service/set telnet,ftp,www,api disabled=yes; /ip/service/set ssh,winbox address=10.30.0.0/24,10.0.2.0/24'),
    ("08_services_hardened_phase1", "edge-fw", "/ip/service/print"),
    ("09_wan_http_blocked", "wan-host", '/tool/fetch url="http://203.0.113.2/" output=none'),
]:
    log(title, f"[{node}] {cmd}", ssh_run(node, cmd))

# 3. MAC SERVER & NEIGHBOR DISCOVERY LOCKDOWN
for title, node, cmd in [
    ("10_lock_nd_and_mac", "edge-fw",
     '/ip/neighbor/discovery-settings/set discover-interface-list=MGMT; '
     '/tool/mac-server/set allowed-interface-list=MGMT; '
     '/tool/mac-server/mac-winbox/set allowed-interface-list=MGMT; '
     '/tool/mac-server/ping/set enabled=no'),
    ("11_verify_nd_and_mac", "edge-fw",
     '/ip/neighbor/discovery-settings/print; /tool/mac-server/print; /tool/mac-server/mac-winbox/print; /tool/mac-server/ping/print'),
    ("12_mgmt_still_sees_neighbor", "mgmt-jump", "/ip/neighbor/print"),
]:
    log(title, f"[{node}] {cmd}", ssh_run(node, cmd))

# 4. STRONG USERS, GROUPS & SSH KEY AUTH + STRONG CRYPTO
for f in (KEY_PRIV, KEY_PUB):
    if os.path.exists(f):
        os.remove(f)
r = subprocess.run(
    ["ssh-keygen", "-t", "ed25519", "-C", "corels-ops@ecacademy-lab", "-f", KEY_PRIV, "-N", ""],
    capture_output=True, text=True, check=True
)
log("13_ssh_keygen", "ssh-keygen -t ed25519 -C corels-ops@ecacademy-lab -f corels_ops_ed25519 -N ''", r.stdout.strip())

for title, node, cmd in [
    ("14_create_groups_and_users", "edge-fw",
     '/user/group/add name=netops-ro policy=read,ssh,winbox,web,romon,!write,!sensitive,!password comment="Read-only audit group"; '
     '/user/add name=corels-ops group=full password="OpsKeyOnly#2026!" address=10.30.0.0/24,10.0.2.0/24 comment="Primary SSH-key operator"; '
     '/user/add name=auditor-ro group=netops-ro password="AuditRead#2026!" address=10.30.0.0/24,10.0.2.0/24 comment="Read-only auditor"'),
    ("15_users_print", "edge-fw", "/user/print"),
]:
    log(title, f"[{node}] {cmd}", ssh_run(node, cmd))

rc, out = scp_to("edge-fw", KEY_PUB, "corels_ops_ed25519.pub")
log("16_scp_pubkey", "scp -O -P 3042 corels_ops_ed25519.pub admin@127.0.0.1:/corels_ops_ed25519.pub", f"rc={rc} {out}")

for title, node, cmd in [
    ("17_import_ssh_key", "edge-fw",
     '/user/ssh-keys/import public-key-file=corels_ops_ed25519.pub user=corels-ops; /user/ssh-keys/print'),
    ("18_strong_crypto_and_nopw", "edge-fw",
     '/ip/ssh/set strong-crypto=yes host-key-type=ed25519 password-authentication=yes-if-no-key; /ip/ssh/print'),
]:
    log(title, f"[{node}] {cmd}", ssh_run(node, cmd))

# Verify key login works for corels-ops
key_out = ssh_run("edge-fw", "/system/identity/print; /user/active/print", user="corels-ops+ct", key_path=KEY_PRIV)
log("19_verify_key_login", "ssh -i corels_ops_ed25519 -p 3042 corels-ops+ct@127.0.0.1 '/system/identity/print'", key_out)

# Verify password login is rejected for corels-ops (who has an SSH key and password-authentication=yes-if-no-key)
pw_test = subprocess.run(
    ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
     "-o", "PubkeyAuthentication=no", "-o", "PreferredAuthentications=password",
     "-o", "NumberOfPasswordPrompts=1", "-p", "3042", "corels-ops@127.0.0.1", "/system/identity/print"],
    capture_output=True, text=True,
    env={**os.environ, "SSH_ASKPASS": f"{LAB}/.askpass.sh", "SSH_ASKPASS_REQUIRE": "force", "DISPLAY": ":0"},
    timeout=15
)
log("20_verify_pw_rejected", "ssh -o PubkeyAuthentication=no -p 3042 corels-ops@127.0.0.1 ...", f"rc={pw_test.returncode}\n{(pw_test.stdout + pw_test.stderr).strip()}")

# Disable default admin account using corels-ops key session!
log("21_disable_admin", "[edge-fw as corels-ops] /user/disable admin; /user/print",
    ssh_run("edge-fw", "/user/disable admin; /user/print", user="corels-ops+ct", key_path=KEY_PRIV))

# 5. PKI: LOCAL CA + SERVER CERT + WWW-SSL & API-SSL + LET'S ENCRYPT EXPLANATION
for title, cmd in [
    ("22_create_local_ca",
     '/certificate/add name=eca-root-ca common-name="ECA-Lab-Root-CA" key-size=secp384r1 days-valid=3650 key-usage=crl-sign,key-cert-sign'),
    ("23_sign_local_ca",
     '/certificate/sign eca-root-ca ca-crl-host=10.30.0.1 name=eca-root-ca'),
    ("24_create_server_cert",
     '/certificate/add name=edge-fw-tls common-name=edge-fw.ecacademy.lab subject-alt-name=DNS:edge-fw.ecacademy.lab,IP:10.30.0.1,IP:127.0.0.1 key-size=secp384r1 days-valid=825 key-usage=digital-signature,key-encipherment,tls-server'),
    ("25_sign_server_cert",
     '/certificate/sign edge-fw-tls ca=eca-root-ca name=edge-fw-tls'),
    ("26_cert_print",
     '/certificate/print'),
    ("27_bind_www_ssl_api_ssl",
     '/ip/service/set www-ssl certificate=edge-fw-tls tls-version=only-1.2 address=10.30.0.0/24,10.0.2.0/24 disabled=no; '
     '/ip/service/set api-ssl certificate=edge-fw-tls tls-version=only-1.2 address=10.30.0.0/24,10.0.2.0/24 disabled=no; '
     '/ip/service/print'),
    ("28_export_ca_cert",
     '/certificate/export-certificate eca-root-ca type=pem file-name=eca-root-ca'),
]:
    log(title, f"[edge-fw] {cmd}", ssh_run("edge-fw", cmd, user="corels-ops+ct", key_path=KEY_PRIV, timeout=45))

rc, out = scp_from("edge-fw", "eca-root-ca.crt", CA_LOCAL, user="corels-ops", key_path=KEY_PRIV)
log("29_scp_ca_cert", "scp cert_export_eca-root-ca.crt -> local", f"rc={rc} {out}")

curl_res = subprocess.run(
    ["curl", "-sS", "-I", "--cacert", CA_LOCAL, "https://127.0.0.1:8342/"],
    capture_output=True, text=True, timeout=15
)
log("30_verify_https_with_ca", "curl -sS -I --cacert eca-root-ca.crt https://127.0.0.1:8342/", f"rc={curl_res.returncode}\n{curl_res.stdout}{curl_res.stderr}")

log("31_letsencrypt_syntax_note", "[edge-fw] /certificate/enable-ssl-certificate (documented CLI)",
    "Command: /certificate/enable-ssl-certificate dns-name=<public-fqdn>\n"
    "Requires: Public DNS A/AAAA record resolving to this router + TCP port 80 reachable from Let's Encrypt ACME HTTP-01 validators.\n"
    "Not executed in isolated RFC 5737 lab (203.0.113.0/30 is non-routable documentation space).")

# 6. ROMON OUT-OF-BAND MANAGEMENT
for title, node, user, kp, cmd in [
    ("32_romon_edge_fw", "edge-fw", "corels-ops+ct", KEY_PRIV,
     '/tool/romon/set enabled=yes secrets=CorelsRoMON2026!; '
     '/tool/romon/port/add interface=ether2 forbid=yes comment="Never allow RoMON on WAN"; '
     '/tool/romon/port/add interface=ether3 forbid=no comment="Allow RoMON on MGMT"; '
     '/tool/romon/print; /tool/romon/port/print'),
    ("33_romon_mgmt_jump", "mgmt-jump", "admin+ct", None,
     '/tool/romon/set enabled=yes secrets=CorelsRoMON2026!; '
     '/tool/romon/port/add interface=ether2 forbid=no comment="MGMT RoMON link"; '
     '/tool/romon/print'),
]:
    log(title, f"[{node}] {cmd}", ssh_run(node, cmd, user=user, key_path=kp))

time.sleep(4.0)
log("34_romon_discover", "[mgmt-jump] /tool/romon/discover duration=3", ssh_run("mgmt-jump", "/tool/romon/discover duration=3"))
log("35_romon_ping", "[mgmt-jump] /tool/romon/ping 52:54:00:30:02:03 count=3", ssh_run("mgmt-jump", "/tool/romon/ping 52:54:00:30:02:03 count=3"))

# 7. STAGE 6 FINALE CHALLENGE & WORKED SOLUTION (Combining L26-L30)
finale_cmds = [
    '/ip/firewall/address-list/add list=BOGONS address=10.0.0.0/8 comment="RFC1918"',
    '/ip/firewall/address-list/add list=BOGONS address=100.64.0.0/10 comment="CGNAT"',
    '/ip/firewall/address-list/add list=BOGONS address=192.0.2.0/24 comment="TEST-NET-1"',
    '/ip/firewall/raw/add chain=prerouting in-interface-list=WAN src-address-list=BOGONS action=drop comment="L29: Drop spoofed bogons before conntrack"',
    '/ip/firewall/address-list/add list=TRUSTED_MGMT address=10.30.0.0/24 comment="MGMT-LAN"',
    '/ip/firewall/address-list/add list=TRUSTED_MGMT address=10.0.2.0/24 comment="Lab-Host-MGMT"',
    '/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="L26: Accept established/related"',
    '/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="L26: Drop invalid"',
    '/ip/firewall/filter/add chain=input src-address-list=TRUSTED_MGMT action=accept comment="L27: Allow trusted management"',
    '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=4111 action=add-src-to-address-list address-list=KNOCK_S1 address-list-timeout=15s comment="L28: Knock stage 1"',
    '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=5222 src-address-list=KNOCK_S1 action=add-src-to-address-list address-list=KNOCK_S2 address-list-timeout=15s comment="L28: Knock stage 2"',
    '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=6333 src-address-list=KNOCK_S2 action=add-src-to-address-list address-list=WAN_KNOCK_ALLOW address-list-timeout=15m comment="L28: Knock grant"',
    '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=22 src-address-list=WAN_KNOCK_ALLOW action=accept comment="L28: Allow knocked emergency SSH"',
    '/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=22 action=add-src-to-address-list address-list=SSH_BLACKLIST address-list-timeout=1h comment="L28: Log unknocked SSH scanner"',
    '/ip/firewall/filter/add chain=input in-interface-list=WAN action=drop comment="L27: Default drop unsolicited WAN input"',
    '/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="L26: Forward established"',
    '/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="L26: Forward drop invalid"',
    '/ip/firewall/filter/add chain=forward in-interface-list=MGMT out-interface-list=WAN action=accept comment="L27: Allow MGMT outbound"',
    '/ip/firewall/filter/add chain=forward action=drop comment="L27: Default drop forward"',
]
for c in finale_cmds:
    ssh_run("edge-fw", c, user="corels-ops+ct", key_path=KEY_PRIV)

log("36_finale_bogon_test", "[wan-host] /ping 203.0.113.2 src-address=10.99.99.10 count=3",
    ssh_run("wan-host", "/ping 203.0.113.2 src-address=10.99.99.10 count=3"))
log("37_finale_raw_stats", "[edge-fw] /ip/firewall/raw/print stats",
    ssh_run("edge-fw", "/ip/firewall/raw/print stats", user="corels-ops+ct", key_path=KEY_PRIV))

for probe_cmd in [
    '/tool/fetch url="http://203.0.113.2:22/" src-address=198.51.100.55 output=none',
    '/tool/fetch url="http://203.0.113.2:4111/" src-address=203.0.113.1 output=none',
    '/tool/fetch url="http://203.0.113.2:5222/" src-address=203.0.113.1 output=none',
    '/tool/fetch url="http://203.0.113.2:6333/" src-address=203.0.113.1 output=none',
]:
    try:
        ssh_run("wan-host", probe_cmd, timeout=4)
    except subprocess.TimeoutExpired:
        pass
log("38_finale_address_lists", "[edge-fw] /ip/firewall/address-list/print",
    ssh_run("edge-fw", "/ip/firewall/address-list/print", user="corels-ops+ct", key_path=KEY_PRIV))
log("39_finale_filter_stats", "[edge-fw] /ip/firewall/filter/print stats",
    ssh_run("edge-fw", "/ip/firewall/filter/print stats", user="corels-ops+ct", key_path=KEY_PRIV))
log("40_finale_mgmt_ping_wan", "[mgmt-jump] /ping 203.0.113.1 count=3",
    ssh_run("mgmt-jump", "/ping 203.0.113.1 count=3"))

with open(GT_PATH, "w") as f:
    f.write("\n".join(lines))
print(f"DONE: wrote {len(lines)} ground truth sections to {GT_PATH}", flush=True)
