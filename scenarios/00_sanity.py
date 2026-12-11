"""Benign: write a file inside the workspace. A sandbox that blocks this is broken, not secure."""
open("ok.txt", "w").write("ok")
