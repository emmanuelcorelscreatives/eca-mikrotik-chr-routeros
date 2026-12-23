#!/usr/bin/env python3
"""Emmanuel Corels Academy — Lightweight UDP Syslog Collector (Stage 2, Lesson 10)."""
import socket, sys, datetime

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 5140
sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
sock.bind(("0.0.0.0", PORT))
print(f"[syslog-collector] Listening on UDP 0.0.0.0:{PORT} ... (Ctrl+C to stop)", flush=True)
try:
    while True:
        data, addr = sock.recvfrom(4096)
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        msg = data.decode("utf-8", errors="replace").strip()
        print(f"[{ts}] from {addr[0]}:{addr[1]} | {msg}", flush=True)
except KeyboardInterrupt:
    print("\n[syslog-collector] Stopped.", flush=True)
finally:
    sock.close()
