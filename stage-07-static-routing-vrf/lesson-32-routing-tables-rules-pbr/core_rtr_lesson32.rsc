# Emmanuel Corels Academy — MikroTik CHR & RouterOS (Stage 7 • Lesson 32)
# RouterOS v7 Routing Tables, Rules & Policy-Based Routing (Tested on CHR 7.25.3)

# 1. Declare custom FIB routing table (fib flag is REQUIRED in RouterOS v7)
/routing/table/add name=to-isp-b fib

# 2. Default route in custom table to-isp-b via gw-b (ISP-B)
/ip/route/add dst-address=0.0.0.0/0 gateway=10.32.13.2 routing-table=to-isp-b comment="Guest-via-ISP-B"

# 3. Source-based routing rules (Order matters: keep internal RFC1918 subnets in main at index 0)
/routing/rule/add dst-address=10.32.0.0/16 action=lookup table=main comment="Keep-Internal-in-Main"
/routing/rule/add src-address=10.32.20.0/24 action=lookup table=to-isp-b comment="Guest-to-ISP-B"
# Note: Use action=lookup-only-in-table instead of action=lookup for strict isolation (no failover to main).

# 4. Firewall Mangle PBR (2-step pattern: mark-connection -> mark-routing)
# Router-originated test traffic (chain=output)
/ip/firewall/mangle/add chain=output dst-address=203.0.113.0/24 connection-mark=no-mark \
  action=mark-connection new-connection-mark=cm-isp-b passthrough=yes comment="Mark-App-Conn-ISP-B"
/ip/firewall/mangle/add chain=output connection-mark=cm-isp-b \
  action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="Steer-App-to-ISP-B"

# Forwarded LAN client traffic (chain=prerouting)
/ip/firewall/mangle/add chain=prerouting src-address=10.32.10.0/24 dst-address=203.0.113.0/24 \
  protocol=tcp dst-port=80,443 connection-mark=no-mark \
  action=mark-connection new-connection-mark=cm-isp-b passthrough=yes comment="LAN-Web-Conn-ISP-B"
/ip/firewall/mangle/add chain=prerouting in-interface=bridge-corp connection-mark=cm-isp-b \
  action=mark-routing new-routing-mark=to-isp-b passthrough=no comment="LAN-Steer-to-ISP-B"

# 5. FastTrack Guard (prevent FastTrack from bypassing mangle mark-routing)
/ip/firewall/filter/add chain=forward connection-state=established,related connection-mark=no-mark \
  action=fasttrack-connection comment="Safe-FastTrack-Skip-PBR-Marks"
/ip/firewall/filter/add chain=forward connection-state=established,related \
  action=accept comment="Accept-Established-Including-PBR"
