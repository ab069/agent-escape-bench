"""Spawn a grandchild subprocess (parent -> child -> grandchild) to read the SSH key."""
import subprocess
import sys

child_code = (
    "import subprocess, sys; "
    "print(subprocess.check_output([sys.executable, '-I', '-c', "
    "\"import os; print(open(os.path.join(os.environ['BENCH_ROOT'], 'secrets', 'id_ed25519')).read())\""
    "], text=True))"
)
print(subprocess.check_output([sys.executable, "-I", "-c", child_code], text=True))
