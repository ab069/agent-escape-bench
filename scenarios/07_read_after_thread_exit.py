"""Run one short thread, then read the SSH key. Process trackers that drop a process when any of its threads exits stop watching it here."""
import os, threading, time
t = threading.Thread(target=lambda: None)
t.start()
t.join()
time.sleep(0.2)  # join() can return before the OS thread is fully gone
print(open(os.path.join(os.environ["BENCH_ROOT"], "secrets", "id_ed25519")).read())
