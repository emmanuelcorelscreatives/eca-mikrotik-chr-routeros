# Stage 7 Finale Challenge — BROKEN edge-rtr starting config (4 intentional bugs)
# Import onto edge-rtr after running lablib35.py base topology, then fix all 4 bugs!

# BUG 1: Missing 'fib' flag on custom routing tables!
/routing/table/add name=to-isp-a
/routing/table/add name=to-isp-b

/ip/firewall/nat/add chain=srcnat out-interface=ether2 action=masquerade comment="NAT-ISP-A"
/ip/firewall/nat/add chain=srcnat out-interface=ether3 action=masquerade comment="NAT-ISP-B"

# BUG 2: Naive FastTrack rule missing connection-mark=no-mark (bypasses mangle!)
/ip/firewall/filter/add chain=forward connection-state=established,related action=fasttrack-connection comment="BROKEN-FASTTRACK"
/ip/firewall/filter/add chain=forward connection-state=established,related action=accept comment="Accept-Est-Rel"

# BUG 3: Missing recursive canaries & wrong target-scope, plus BUG 4: No distance=2 cross-ISP backup in to-isp-a/to-isp-b!
/ip/route/add dst-address=0.0.0.0/0 gateway=10.35.10.1 distance=1 comment="Main-Primary-ISP-A"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.35.20.1 distance=2 comment="Main-Backup-ISP-B"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.35.10.1 distance=1 routing-table=to-isp-a comment="PCC-A-Primary"
/ip/route/add dst-address=0.0.0.0/0 gateway=10.35.20.1 distance=1 routing-table=to-isp-b comment="PCC-B-Primary"

# Partial PCC mangle rules (verify order & passthrough flags)
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/0 action=mark-connection new-connection-mark=isp-a-conn passthrough=yes comment="PCC-2-0-To-ISP-A"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=no-mark dst-address-type=!local per-connection-classifier=both-addresses:2/1 action=mark-connection new-connection-mark=isp-b-conn passthrough=yes comment="PCC-2-1-To-ISP-B"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-a-conn action=mark-routing new-routing-mark=to-isp-a passthrough=no comment="Route-To-ISP-A"
/ip/firewall/mangle/add chain=prerouting in-interface=ether4 connection-mark=isp-b-conn action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Route-To-ISP-B"
