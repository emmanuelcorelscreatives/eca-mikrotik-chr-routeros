# Lesson 30 (Stage 6 Finale) — edge-fw Hardened Management Plane & Unified Firewall
# RouterOS CHR 7.25.3 | Emmanuel Corels Academy (www.emmanuelcorels.com)
# Note: Replace placeholder passwords/secrets before production deployment.

# 1. Interface Lists & Addressing
/interface/list/add name=WAN
/interface/list/add name=MGMT
/interface/list/member/add list=WAN interface=ether2
/interface/list/member/add list=MGMT interface=ether3
/interface/list/member/add list=MGMT interface=ether1
/ip/address/add address=203.0.113.2/30 interface=ether2 comment="WAN-Uplink"
/ip/address/add address=10.30.0.1/24 interface=ether3 comment="Trusted-MGMT-LAN"
/ip/route/add dst-address=198.51.100.0/24 gateway=203.0.113.1

# 2. Disable Plaintext Services & Lock available-from
/ip/service/set telnet,ftp,www,api disabled=yes
/ip/service/set ssh,winbox address=10.30.0.0/24,10.0.2.0/24

# 3. Layer 2 Lockdown (Neighbor Discovery & MAC Servers)
/ip/neighbor/discovery-settings/set discover-interface-list=MGMT
/tool/mac-server/set allowed-interface-list=MGMT
/tool/mac-server/mac-winbox/set allowed-interface-list=MGMT
/tool/mac-server/ping/set enabled=no

# 4. Least-Privilege Group, Named Users, SSH Keys & Strong Crypto
/user/group/add name=netops-ro policy=read,ssh,winbox,web,romon,!write,!sensitive,!password comment="Read-only audit group"
/user/add name=corels-ops group=full password="CHANGE_ME_OPS_STRONG_PW" address=10.30.0.0/24,10.0.2.0/24 comment="Primary SSH-key operator"
/user/add name=auditor-ro group=netops-ro password="CHANGE_ME_RO_STRONG_PW" address=10.30.0.0/24,10.0.2.0/24 comment="Read-only auditor"
# Upload corels_ops_ed25519.pub via scp -O, then import:
# /user/ssh-keys/import public-key-file=corels_ops_ed25519.pub user=corels-ops
/ip/ssh/set strong-crypto=yes host-key-type=ed25519 password-authentication=yes-if-no-key
# Verify key login as corels-ops BEFORE disabling admin:
# /user/disable admin

# 5. Local EC secp384r1 PKI + TLS 1.2 (www-ssl & api-ssl)
/certificate/add name=eca-root-ca common-name="ECA-Lab-Root-CA" key-size=secp384r1 days-valid=3650 key-usage=crl-sign,key-cert-sign
/certificate/sign eca-root-ca ca-crl-host=10.30.0.1 name=eca-root-ca
/certificate/add name=edge-fw-tls common-name=edge-fw.ecacademy.lab subject-alt-name=DNS:edge-fw.ecacademy.lab,IP:10.30.0.1,IP:127.0.0.1 key-size=secp384r1 days-valid=825 key-usage=digital-signature,key-encipherment,tls-server
/certificate/sign edge-fw-tls ca=eca-root-ca name=edge-fw-tls
/ip/service/set www-ssl certificate=edge-fw-tls tls-version=only-1.2 address=10.30.0.0/24,10.0.2.0/24 disabled=no
/ip/service/set api-ssl certificate=edge-fw-tls tls-version=only-1.2 address=10.30.0.0/24,10.0.2.0/24 disabled=no
# Export public CA cert for client trust:
# /certificate/export-certificate eca-root-ca type=pem file-name=eca-root-ca
# For internet-facing routers with public DNS + TCP 80 reachable by ACME:
# /certificate/enable-ssl-certificate dns-name=fw.yourdomain.com

# 6. RoMON Out-of-Band Overlay (Forbid WAN, Allow MGMT)
/tool/romon/set enabled=yes secrets="CHANGE_ME_ROMON_SECRET"
/tool/romon/port/add interface=ether2 forbid=yes comment="Never allow RoMON on WAN"
/tool/romon/port/add interface=ether3 forbid=no comment="Allow RoMON on MGMT"

# 7. Unified Stage 6 Firewall (L26-L30 Combined)
/ip/firewall/address-list/add list=BOGONS address=10.0.0.0/8 comment="RFC1918"
/ip/firewall/address-list/add list=BOGONS address=100.64.0.0/10 comment="CGNAT"
/ip/firewall/address-list/add list=BOGONS address=192.0.2.0/24 comment="TEST-NET-1"
/ip/firewall/raw/add chain=prerouting in-interface-list=WAN src-address-list=BOGONS action=drop comment="L29: Drop spoofed bogons before conntrack"

/ip/firewall/address-list/add list=TRUSTED_MGMT address=10.30.0.0/24 comment="MGMT-LAN"
/ip/firewall/address-list/add list=TRUSTED_MGMT address=10.0.2.0/24 comment="Lab-Host-MGMT"

/ip/firewall/filter/add chain=input connection-state=established,related,untracked action=accept comment="L26: Accept established/related"
/ip/firewall/filter/add chain=input connection-state=invalid action=drop comment="L26: Drop invalid"
/ip/firewall/filter/add chain=input src-address-list=TRUSTED_MGMT action=accept comment="L27: Allow trusted management"
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=4111 action=add-src-to-address-list address-list=KNOCK_S1 address-list-timeout=15s comment="L28: Knock stage 1"
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=5222 src-address-list=KNOCK_S1 action=add-src-to-address-list address-list=KNOCK_S2 address-list-timeout=15s comment="L28: Knock stage 2"
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=6333 src-address-list=KNOCK_S2 action=add-src-to-address-list address-list=WAN_KNOCK_ALLOW address-list-timeout=15m comment="L28: Knock grant"
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=22 src-address-list=WAN_KNOCK_ALLOW action=accept comment="L28: Allow knocked emergency SSH"
/ip/firewall/filter/add chain=input in-interface-list=WAN protocol=tcp dst-port=22 action=add-src-to-address-list address-list=SSH_BLACKLIST address-list-timeout=1h comment="L28: Log unknocked SSH scanner"
/ip/firewall/filter/add chain=input in-interface-list=WAN action=drop comment="L27: Default drop unsolicited WAN input"

/ip/firewall/filter/add chain=forward connection-state=established,related,untracked action=accept comment="L26: Forward established"
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop comment="L26: Forward drop invalid"
/ip/firewall/filter/add chain=forward in-interface-list=MGMT out-interface-list=WAN action=accept comment="L27: Allow MGMT outbound"
/ip/firewall/filter/add chain=forward action=drop comment="L27: Default drop forward"
