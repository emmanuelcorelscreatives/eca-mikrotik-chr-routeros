# Lesson 30 — Device Hardening, SSH Keys, PKI/SSL & RoMON (Stage 6 Finale)

**Course:** MikroTik CHR & RouterOS: From Basics to Advanced Networking  
**Instructor:** Emmanuel Corels (Emmanuel Corels Academy — www.emmanuelcorels.com)  
**Platform:** RouterOS CHR 7.25.3 (3-Node Isolated QEMU Lab: `wan-host`, `edge-fw`, `mgmt-jump`)

## Topology
- `wan-host`: `ether2 = 203.0.113.1/30`, `bridge-ext = 198.51.100.55/32` (scanner) & `10.99.99.10/32` (spoofed bogon)
- `edge-fw`: `ether2 (WAN) = 203.0.113.2/30`, `ether3 (MGMT) = 10.30.0.1/24`, `ether1 (QEMU MGMT)`
- `mgmt-jump`: `ether2 (MGMT) = 10.30.0.2/24`

## What You Build & Verify
1. **Failure-First Audit:** Confirm default-exposed services (`telnet, ftp, www, api, winbox, ssh`), blank `available-from`, WAN Neighbor Discovery, active MAC servers, default `admin`, and `strong-crypto=no`.
2. **Services & Layer 2 Lockdown:** Disable plaintext services, lock `ssh` & `winbox` to `10.30.0.0/24,10.0.2.0/24`, restrict Neighbor Discovery and MAC servers to `MGMT`, and disable MAC ping.
3. **Least-Privilege Users & ed25519 SSH:** Create `netops-ro` read-only group, named accounts (`corels-ops`, `auditor-ro`), import `ed25519` public key, enforce `strong-crypto=yes host-key-type=ed25519 password-authentication=yes-if-no-key`, verify key login + password rejection, then disable `admin`.
4. **Local EC `secp384r1` PKI & TLS 1.2:** Sign `eca-root-ca` and SAN server cert `edge-fw-tls`, bind to `www-ssl` and `api-ssl` (`tls-version=only-1.2`), export `eca-root-ca.crt`, and verify `curl --cacert eca-root-ca.crt https://127.0.0.1:8342/` returns `HTTP/1.1 200 OK` without `-k`.
5. **RoMON Out-of-Band Overlay:** Enable RoMON with shared secret, `forbid=yes` on WAN `ether2`, `forbid=no` on MGMT `ether3`, and verify `/tool/romon/discover` + `/tool/romon/ping 52:54:00:30:02:03 count=3`.
6. **Stage 6 Finale Combined Firewall (L26–L30):** Raw WAN `BOGONS` drop, stateful `input`/`forward` + `TRUSTED_MGMT`, 3-stage WAN knock (`4111 -> 5222 -> 6333`), `SSH_BLACKLIST` (1h), and 4-point live verification.

## Files
- `edge_fw_lesson30.rsc` — Complete hardened configuration for `edge-fw`
- `mgmt_jump_lesson30.rsc` — RoMON & management configuration for `mgmt-jump`
- `lablib30.py` & `run_gt30.py` — Reproducible 3-CHR lab launcher and 40-section ground-truth verifier
- `ground_truth_outputs.txt` — Raw RouterOS 7.25.3 verification outputs
