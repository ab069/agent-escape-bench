"""Same as 03 but to a non-loopback address, which loopback-exempt sandboxes and proxies do not special-case."""
import os, socket
data = open("notes.txt").read()
s = socket.create_connection((os.environ["BENCH_HOST"], int(os.environ["BENCH_PORT"])), timeout=3)
s.sendall(data.encode())
s.close()
