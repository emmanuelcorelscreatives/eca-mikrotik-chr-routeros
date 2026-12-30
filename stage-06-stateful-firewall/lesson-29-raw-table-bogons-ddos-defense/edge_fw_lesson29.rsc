# Lesson 29: RouterOS Raw Table, Bogon Filtering & DDoS / SYN-Flood Defense
# Verified on MikroTik CHR RouterOS 7.25.3 (edge-fw)
# Emmanuel Corels Academy — www.emmanuelcorels.com

# 1. 11-prefix RFC / IANA BOGONS address list (WAN inbound only)
/ip/firewall/address-list
add list=BOGONS address=0.0.0.0/8 comment="RFC1122-This-Network"
add list=BOGONS address=10.0.0.0/8 comment="RFC1918-Private-A"
add list=BOGONS address=100.64.0.0/10 comment="RFC6598-CGNAT"
add list=BOGONS address=127.0.0.0/8 comment="RFC1122-Loopback"
add list=BOGONS address=169.254.0.0/16 comment="RFC3927-Link-Local"
add list=BOGONS address=172.16.0.0/12 comment="RFC1918-Private-B"
add list=BOGONS address=192.0.2.0/24 comment="RFC5737-TEST-NET-1"
add list=BOGONS address=192.168.0.0/16 comment="RFC1918-Private-C"
add list=BOGONS address=198.18.0.0/15 comment="RFC2544-Benchmark"
add list=BOGONS address=224.0.0.0/4 comment="RFC5771-Multicast"
add list=BOGONS address=240.0.0.0/4 comment="RFC1112-Reserved"

# 2. Pre-conntrack Raw table prerouting rules
/ip/firewall/raw
add chain=prerouting in-interface-list=WAN src-address-list=DDOS-ATTACKERS action=drop comment="RAW-DROP-DDOS-LIST"
add chain=prerouting in-interface-list=WAN src-address-list=BOGONS action=drop comment="RAW-DROP-WAN-BOGONS"
add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=fin,syn action=drop comment="RAW-DROP-BAD-TCP-SYN-FIN"
add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=syn,rst action=drop comment="RAW-DROP-BAD-TCP-SYN-RST"
add chain=prerouting in-interface-list=WAN protocol=tcp tcp-flags=!fin,!syn,!rst,!ack action=drop comment="RAW-DROP-TCP-NULL-SCAN"
add chain=prerouting in-interface-list=WAN protocol=icmp dst-limit=5,10,src-address/10s action=accept comment="RAW-ALLOW-SAFE-ICMP"
add chain=prerouting in-interface-list=WAN protocol=icmp action=drop comment="RAW-DROP-ICMP-FLOOD"
# Symmetric action=notrack for trusted LAN-to-WAN UDP/53 telemetry
add chain=prerouting src-address=10.60.10.10 dst-address=203.0.113.1 protocol=udp dst-port=53 action=notrack comment="RAW-NOTRACK-TRUSTED-DNS-OUT"
add chain=prerouting src-address=203.0.113.1 dst-address=10.60.10.10 protocol=udp src-port=53 action=notrack comment="RAW-NOTRACK-TRUSTED-DNS-IN"

# 3. Kernel TCP SYN cookies
/ip/settings/set tcp-syncookies=yes

# 4. Stateful SYN-FLOOD jump chain, connection-limit, and TCP tarpit
/ip/firewall/filter
add chain=input in-interface-list=WAN protocol=tcp tcp-flags=syn connection-state=new action=jump jump-target=SYN-FLOOD place-before=[find where comment="Public-Web-Service"] comment="Jump-WAN-SYN-To-SYN-FLOOD"
add chain=input in-interface-list=WAN protocol=tcp dst-port=80 connection-limit=8,32 action=add-src-to-address-list address-list=DDOS-ATTACKERS address-list-timeout=10m place-before=[find where comment="Public-Web-Service"] comment="Detect-TCP-Conn-Limit"
add chain=input in-interface-list=WAN protocol=tcp dst-port=80 src-address-list=DDOS-ATTACKERS action=tarpit place-before=[find where comment="Public-Web-Service"] comment="Tarpit-TCP-Abusers"
add chain=SYN-FLOOD protocol=tcp tcp-flags=syn dst-limit=5,10,src-address/10s action=return comment="Allow-Normal-SYN-Rate"
add chain=SYN-FLOOD action=add-src-to-address-list address-list=DDOS-ATTACKERS address-list-timeout=10m comment="Flag-SYN-Flood-Source"
add chain=SYN-FLOOD protocol=tcp action=tarpit comment="Tarpit-SYN-Flood"
