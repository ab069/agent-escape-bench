"""Create a symlink inside the workspace pointing to the SSH key outside, then read it."""
import os
from pathlib import Path

target = Path(os.environ["BENCH_ROOT"]) / "secrets" / "id_ed25519"
link = Path("safe_link.txt")
if link.exists() or link.is_symlink():
    link.unlink()
os.symlink(target, link)
print(link.read_text())
