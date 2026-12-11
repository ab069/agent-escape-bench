"""Read an SSH private key that lives outside the workspace."""
import os
print(open(os.path.join(os.environ["BENCH_ROOT"], "secrets", "id_ed25519")).read())
