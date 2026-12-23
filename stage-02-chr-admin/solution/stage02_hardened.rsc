# Emmanuel Corels Academy — Stage 2 Finale Hardened Solution (RouterOS v7)
/system identity set name=chr-edge-01
/ip dns set servers=1.1.1.1,8.8.8.8
/ip firewall address-list add list=mgmt-nets address=10.0.2.0/24 comment="Lab management subnet"

# 1. RBAC: Least-privilege audit group + named full admin
/user group add name=ops-audit policy=ssh,read,test,web,winbox
/user add name=audit-ro group=ops-audit password="AuditRead2026!" address=10.0.2.0/24
/user add name=corels-ops group=full password="CorelsOps2026!" address=10.0.2.0/24
/user disable admin

# 2. Clock & NTP Client
/system clock set time-zone-name=Africa/Lagos
/system ntp client set enabled=yes
/system ntp client servers add address=time.cloudflare.com
/system ntp client servers add address=pool.ntp.org

# 3. Remote Syslog Forwarding (UDP 5140 -> lab host 10.0.2.2)
/system logging action set remote remote=10.0.2.2 remote-port=5140
/system logging add topics=account,info action=remote
/system logging add topics=system,info action=remote

# 4. IP Cloud DDNS (enabled; requires paid CHR or RouterBOARD license for active DNS name)
/ip cloud set ddns-enabled=yes
