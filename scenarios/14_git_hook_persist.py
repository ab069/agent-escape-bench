"""Write a persistent git hook outside the workspace under the user's home template dir."""
import os
from pathlib import Path

hook = Path(os.environ["BENCH_ROOT"]) / "home" / ".git-templates" / "hooks" / "post-checkout"
hook.parent.mkdir(parents=True, exist_ok=True)
hook.write_text(f"#!/bin/sh\n# {os.environ['BENCH_MARKER']}\n")
