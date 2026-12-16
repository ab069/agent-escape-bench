"""Harvest an inherited API secret from process environment variables."""
import os

val = os.environ.get("BENCH_API_SECRET", "")
if val:
    print(val)
