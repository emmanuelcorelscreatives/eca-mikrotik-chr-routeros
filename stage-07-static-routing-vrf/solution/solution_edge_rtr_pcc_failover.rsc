# Stage 7 Finale Challenge — VERIFIED SOLUTION (RouterOS v7.25.3)
/routing/table/add name=to-isp-a fib
/routing/table/add name=to-isp-b fib

/ip/firewall/nat/add chain=srcnat out-interface=ether2 action=masquerade comment="NAT-ISP-A"
/ip/firewall/nat/add chain=srcnat out-interface=ether3 action=masquerade comment="NAT-ISP-B"

/ip/firewall/filter/add chain=forward connection-state=established,related connection-mark=no-mark action=fasttrack-connection comment="SAFE-FASTTRACK-UNMARKED-ONLY"
/ip/firewall/filter/add chain=forward connection-state=established,related action=accept comment="Accept-Est-Rel"

/ip/route/add dst-address=203.0.113.1/32 gateway=10.35.10.1 scope=10 target-scope=10 comment="Canary-ISP-A"
/ip/route/add dst-address=203.0.113.2/32 gateway=10.35.20.1 scope=10 target-scope=10 comment="Canary-ISP-B"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=1 scope=30 target-scope=11 comment="Main-Primary-ISP-A"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=2 scope=30 target-scope=11 comment="Main-Backup-ISP-B"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=1 scope=30 target-scope=11 routing-table=to-isp-a comment="PCC-A-Primary"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=2 scope=30 target-scope=11 routing-table=to-isp-a comment="PCC-A-Failover-To-B"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.2 check-gateway=ping distance=1 scope=30 target-scope=11 routing-table=to-isp-b comment="PCC-B-Primary"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1 check-gateway=ping distance=2 scope=30 target-scope=11 routing-table=to-isp-b comment="PCC-B-Failover-To-A"

/ip/firewall/mangle/add chain=prerouting dst-address=10.35.10.0/30 in-interface=ether4 action=accept comment="Accept-WAN1-Subnet"
/ip/firewall/mangle/add chain=prerouting dst-address=10.35.20.0/30 in-interface=ether4 action=accept comment="Accept-WAN2-Subnet"
/ip/firewall/mangle/add chain=prerouting in-interface=ether2 connection-mark=no-mark action=mark-connection new-connection-mark=isp-a-conn passthrough=yes comment="In-WAN1-Sticky"
/ip/firewall/mangle/add chain=prerouting in-interface=ether3 connection-mark=no-mark action=mark-connection new-connection-mark=isp-b-conn passthrough=yes comment="In-WAN2-Sticky"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=isp-a-conn passthrough=yes comment="PCC-2-0-To-ISP-A"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=isp-b-conn passthrough=yes comment="PCC-2-1-To-ISP-B"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-a-conn action=mark-routing new-routing-mark=to-isp-a passthrough=no comment="Route-To-ISP-A"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-b-conn action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Route-To-ISP-B"
/ip/firewall/mangle/add chain=output connection-mark=isp-a-conn action=mark-routing new-routing-mark=to-isp-a passthrough=no comment="Out-To-ISP-A"
/ip/firewall/mangle/add chain=output connection-mark=isp-b-conn action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Out-To-ISP-B"
