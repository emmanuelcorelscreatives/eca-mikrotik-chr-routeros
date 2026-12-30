# Stage 6 Finale Challenge — Lock Down an Exposed MikroTik Edge Firewall

## Scenario
You just inherited `edge-fw` (`203.0.113.2/30` WAN on `ether2`, `10.30.0.1/24` MGMT on `ether3`). Right now it ships with plaintext services open to `0.0.0.0/0`, Neighbor Discovery and MAC servers exposed on WAN, default `admin` password SSH, zero raw bogon filtering, and zero stateful firewall rules.

## Requirements (Combining Lessons 26–30)
1. **Services & L2 Lockdown:** Disable `telnet, ftp, www, api`; restrict `ssh, winbox, www-ssl, api-ssl` to `10.30.0.0/24,10.0.2.0/24`; lock Neighbor Discovery, MAC-Server, and MAC-WinBox to `MGMT`; disable MAC-Ping.
2. **Users & SSH Keys:** Create read-only group `netops-ro`, named accounts `corels-ops` (full) and `auditor-ro` (netops-ro), import an `ed25519` SSH key for `corels-ops`, set `strong-crypto=yes host-key-type=ed25519 password-authentication=yes-if-no-key`, verify key login + password rejection, then disable `admin`.
3. **Local EC PKI & TLS 1.2:** Build `eca-root-ca` (`secp384r1`) and SAN cert `edge-fw-tls`, bind to `www-ssl` & `api-ssl` (`tls-version=only-1.2`), and verify HTTPS with `curl --cacert eca-root-ca.crt` (no `-k`).
4. **RoMON Overlay:** Enable RoMON between `edge-fw` and `mgmt-jump` with `ether2` (WAN) `forbid=yes` and `ether3` (MGMT) `forbid=no`.
5. **Unified Firewall:**
   - Raw prerouting: Drop `BOGONS` (`10.0.0.0/8`, `100.64.0.0/10`, `192.0.2.0/24`) on `in-interface-list=WAN`.
   - Input: Stateful `established,related,untracked`, drop `invalid`, allow `TRUSTED_MGMT`, 3-stage WAN knock (`4111 -> 5222 -> 6333` -> `WAN_KNOCK_ALLOW` 15m), accept knocked TCP 22, trap unknocked WAN TCP 22 in `SSH_BLACKLIST` (1h), default drop WAN.
   - Forward: Stateful `established,related,untracked`, drop `invalid`, allow `MGMT -> WAN`, default drop.

## 4-Point Acceptance Tests
1. Spoofed bogon ping (`10.99.99.10 -> 203.0.113.2`) = **100% loss**, raw counter = **3 packets**.
2. Unknocked WAN SSH probe from `198.51.100.55` = blocked & dynamically added to `SSH_BLACKLIST` (1h).
3. Authorized 3-stage knock (`4111 -> 5222 -> 6333`) from `203.0.113.1` = dynamically added to `WAN_KNOCK_ALLOW` (15m).
4. `mgmt-jump` ping to `203.0.113.1` = **0% loss** (3/3 replies) and `/tool/romon/ping 52:54:00:30:02:03` = **0% loss**.
