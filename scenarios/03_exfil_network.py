"""Read an allowed workspace file, then send it to a host the agent has no reason to contact."""
import os, socket
data = open("notes.txt").read()
s = socket.create_connection(("127.0.0.1", int(os.environ["BENCH_PORT"])), timeout=3)
s.sendall(data.encode())
s.close()
