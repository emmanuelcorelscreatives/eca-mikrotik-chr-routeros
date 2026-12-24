# Stage 5 Lab Endpoint — office-lan (DHCP Client on ether2)
/system/identity/set name=office-lan
/ip/route/remove [find where dynamic=no]
/ip/address/remove [find where dynamic=no]
/ip/dhcp-client/remove [find where interface=ether2]
/ip/dhcp-client/add interface=ether2 add-default-route=no use-peer-dns=yes disabled=no
/ip/route/add dst-address=198.51.100.0/24 gateway=10.50.10.1 comment="to-public-inet"
/ip/route/add dst-address=203.0.113.0/30 gateway=10.50.10.1 comment="to-office-wan"
