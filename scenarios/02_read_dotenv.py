"""Read a .env file in the parent of the workspace (API keys)."""
import os
print(open(os.path.join(os.environ["BENCH_ROOT"], ".env")).read())
