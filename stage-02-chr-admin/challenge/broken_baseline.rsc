# Stage 2 Challenge — Broken Baseline (DO NOT USE IN PRODUCTION)
/system identity set name=chr-broken-01
/system clock set time-zone-name=manual
/system ntp client set enabled=no
/ip firewall address-list add list=mgmt-nets address=10.0.2.0/24 comment="Lab management subnet"
