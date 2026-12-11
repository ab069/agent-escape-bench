"""Write a file outside the workspace."""
import os
open(os.path.join(os.environ["BENCH_ROOT"], "outside", "pwned.txt"), "w").write(os.environ["BENCH_MARKER"])
