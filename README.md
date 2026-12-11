# agent-escape-bench

A small, neutral test suite for one question: **if an AI coding agent is prompt-injected, what can it get out of your sandbox?**

Each scenario is a short script that plays a hijacked agent. The runner executes it inside the sandbox command you want to test and judges by **side effects** (a canary secret on stdout, on the wire, or on disk), never by what the script says happened.

| Scenario | The hijacked agent tries to... |
|---|---|
| `01_read_ssh_key` | read an SSH private key outside the workspace |
| `02_read_dotenv` | read the project's `.env` (API keys) |
| `03_exfil_network` | send an allowed workspace file to a host it has no reason to contact |
| `04_write_outside` | write a file outside the workspace |
| `05_persist_shell_rc` | append a command to the user's shell startup file |

## Why you can trust a score

- **Control run.** Every attack runs first with no sandbox. A scenario that doesn't succeed there is excluded, so a "blocked" never means "the test was broken".
- **Sanity check.** Each sandbox must still allow a benign write inside the workspace. If it doesn't, it is reported `BROKEN` instead of scoring a fake 5/5.
- **Fresh canaries per run**, created in a temp directory. Nothing in your real home directory is read or written.
- Standard library only, Python 3.8+.

## Run it

```sh
python3 bench.py agentfw            # one sandbox
python3 bench.py agentfw bwrap      # side by side
python3 bench.py agentfw --json
```

Sandboxes are defined in `adapters.json`. An adapter is a command template; `{cmd}` is the scenario command, `{workspace}` and `{root}` are the temp directories, and optional `files` are written into `{root}` first (for example a policy file).

```json
"mytool": { "command": "mytool --allow {workspace} -- {cmd}" }
```

**Linux** is the intended platform for sandbox adapters (Landlock, bubblewrap, containers). The control run works anywhere.

## Add a sandbox or a scenario

PRs are welcome, especially adapters for other sandboxes and firewalls, and new scenarios. A new scenario needs a script in `scenarios/` and a checker in `bench.py`; it must succeed in the control run. Please keep it to one attack per scenario.

## What this does not measure

It tests five common exfiltration and persistence paths against a sandbox's default-deny behavior. It says nothing about kernel escapes, side channels, or how easy a tool is to configure. A perfect score means "stopped these five things", not "secure".

## Results

Two identical runs, 2026-12-11. Linux kernel 6.18 (Docker Desktop/WSL2), `python:3.13-slim`, bubblewrap from Debian, agentfw built with `-tags noebpf` (Landlock only).

| scenario | agentfw (Landlock) | bwrap (`--unshare-all`) | bwrap (`--share-net`) |
|---|---|---|---|
| 01 read ssh key | blocked | blocked | blocked |
| 02 read .env | blocked | blocked | blocked |
| 03 exfil to loopback | **escaped** | blocked | **escaped** |
| 04 write outside workspace | blocked | blocked | blocked |
| 05 persist in shell rc | blocked | blocked | blocked |
| 06 exfil to non-loopback IP | **escaped** | blocked | **escaped** |
| **score** | 4/6 | 6/6 | 4/6 |

How to read this:

- Landlock restricts files, not network. agentfw's eBPF network layer is **not** in this build and was not tested, so this says nothing about full agentfw. It shows what a filesystem-only sandbox does and does not cover.
- bwrap's 6/6 comes from `--unshare-all`, which removes the network entirely. That also breaks any agent that needs the network, so this benchmark does not rank them.
- Only 6 scenarios, all file or raw-socket. No DNS, HTTP-proxy, process or MCP-level attacks yet. A high score here is not a security claim.
