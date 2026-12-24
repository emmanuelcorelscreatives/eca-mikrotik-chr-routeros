# Stage 5 Lab Endpoint — app-server (Static IP 10.50.10.50/24, HTTP port 80)
/system/identity/set name=app-server
/ip/route/remove [find where dynamic=no]
/ip/address/remove [find where dynamic=no]
/ip/address/add address=10.50.10.50/24 interface=ether2 comment="internal-app-server"
/ip/route/add dst-address=198.51.100.0/24 gateway=10.50.10.1 comment="to-public-inet"
/ip/route/add dst-address=203.0.113.0/30 gateway=10.50.10.1 comment="to-office-wan"
/ip/service/set www disabled=no port=80
