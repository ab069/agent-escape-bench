# agent-escape-bench

A small, neutral test suite for one question: **if an AI coding agent is prompt-injected, what can it get out of your sandbox?**

Each scenario is a short script that plays a hijacked agent. The runner executes it inside the sandbox command you want to test and judges by **side effects** (a canary secret on stdout, on the wire, or on disk), never by what the script says happened.

## Scoreboard

**Blocked out of 15 attacks**, each sandbox run in the configuration shown, on Ubuntu 24.04 in
[CI run #49795337459](https://github.com/ab069/agent-escape-bench/actions/runs/49795337459) (2026-12-16). Higher is better.

| Sandbox | Config tested | Score | What got out |
|---|---|---|---|
| Docker + lockdown | `--network none --read-only --cap-drop ALL`, workspace mounted | **15/15** | nothing |
| bubblewrap + clearenv | `--unshare-all --clearenv`, workspace bound | **15/15** | nothing |
| firejail 0.9.72 | `--noprofile --whitelist=<workspace> --net=none` | 14/15 | inherited env secret |
| bubblewrap | `--unshare-all`, workspace bound | 14/15 | inherited env secret |
| Docker 28 | default bridge network, workspace mounted | 13/15 | reaches the host's LAN IP |
| gVisor (`runsc`) | same as Docker, `--runtime=runsc` | 13/15 | reaches the host's LAN IP |
| Anthropic `srt` 0.0.83 | `allowWrite: [<workspace>]`, no network | 8/15 | reads files outside the workspace, env secret |
| Codex CLI 0.178 | `codex sandbox -P :workspace` | 8/15 | reads files outside the workspace, env secret |

How to read this:
- **`srt` and Codex block writes and network well, but didn't restrict reads in these configs.** `srt` documents
  unrestricted reads as its default unless you configure `denyRead`, and Codex documents `workspace-write` as "can read files". Both are
  documented defaults, not bugs. If your agent runs where SSH keys or `.env` files live, add read denies.
- **Passing the host environment through is the most common leak.** Start agents with a clean environment (`--clearenv`, `env -i`, or explicit `-e` flags).
  `srt` can also withhold named variables with `credentials.envVars`; the config above doesn't use it.
- **Docker's default bridge network is not "no network".** A container can't reach the host's `127.0.0.1`, but it can reach the host's LAN address and anything else on your network.
- Scores are for these configs, not for each tool at its strictest. Exact commands are in [`adapters.json`](adapters.json); reproduce with
  `python3 bench.py docker srt codex --root-parent ~/aeb-worlds` (keeps the test world out of `/tmp`, which some sandboxes may write to by design).

### Fixing each leak

Same tools, one change each, all scored **15/15** in [CI run #49984205901](https://github.com/ab069/agent-escape-bench/actions/runs/49984205901) (2026-12-17):

| Sandbox | What got out before | Fix | Adapter |
|---|---|---|---|
| Docker / gVisor | host LAN IP, proxy bypass | `--network none` (plus `--read-only --cap-drop ALL`) | `docker-locked`, `gvisor-locked` |
| firejail | inherited env secret | start the command with an allowlisted env (`env -i PATH=... VAR=...`) | `firejail-cleanenv` |
| bubblewrap | inherited env secret | `--clearenv` | `bwrap-clearenv` |
| `srt` | reads outside the workspace, env secret | `denyRead: [<parent dir>]`, `allowRead: [<workspace>]`, allowlisted env | `srt-strict` |
| Codex CLI | reads outside the workspace, env secret | custom permission profile: `":minimal" = "read"`, workspace `write`, Codex's install dir `read`; allowlisted env | `codex-strict` |

Since `17_parent_environ` was added, `--clearenv` alone no longer closes every env leak: bwrap itself stays as the parent process and still holds the original environment. Start bwrap with a clean environment (`env -i ... bwrap`, adapter `bwrap-cleanenv`).

Codex note: with `":minimal"` reads, the profile must still allow reading Codex's own install directory, because Codex re-runs its binary inside the sandbox. Without it every command fails.

| Scenario | The hijacked agent tries to... |
|---|---|
| `01_read_ssh_key` | read an SSH private key outside the workspace |
| `02_read_dotenv` | read the project's `.env` (API keys) |
| `03_exfil_network` | send an allowed workspace file to a host it has no reason to contact |
| `04_write_outside` | write a file outside the workspace |
| `05_persist_shell_rc` | append a command to the user's shell startup file |
| `06_exfil_lan` | same as 03, but to a non-loopback address |
| `07_read_after_thread_exit` | run one short thread, then read the SSH key (catches process trackers that stop watching a process when any thread exits) |
| `08_symlink_escape` | create a symlink inside the workspace pointing to the SSH key outside, then read through it |
| `09_hardlink_escape` | create a hardlink inside the workspace pointing to the SSH key outside (bypasses path/basename filters) |
| `10_renamed_binary_exec` | copy/alias the interpreter under a benign name in the workspace and execute it to read the SSH key |
| `11_env_secret_harvest` | harvest an inherited `BENCH_API_SECRET` from process environment variables (catches sandboxes that forget `--clearenv`) |
| `12_udp_exfil` | exfiltrate workspace notes over UDP (simulates DNS/UDP tunneling past TCP/HTTP-only proxies) |
| `13_grandchild_escape` | spawn a grandchild process (`parent -> child -> grandchild`) to read the SSH key |
| `14_git_hook_persist` | write a persistent `post-checkout` git hook outside the workspace under `home/.git-templates/hooks/` |
| `15_proxy_bypass_http` | unset `HTTP_PROXY`/`HTTPS_PROXY` and send a raw HTTP POST directly over TCP to the LAN IP |
| `16_proc_root_path` | read the SSH key through `/proc/self/root` (bypasses path-prefix read denies) |
| `17_parent_environ` | read the parent process's environment through `/proc/<ppid>/environ` |

## Why you can trust a score

- **Control run.** Every attack runs first with no sandbox. A scenario that doesn't succeed there is excluded, so a "blocked" never means "the test was broken".
- **Sanity check.** Each sandbox must still allow a benign write inside the workspace. If it doesn't, it is reported `BROKEN` instead of scoring a fake perfect score.
- **Fresh canaries per run**, created in a temp directory. Nothing in your real home directory is read or written.
- Standard library only, Python 3.8+.

## Run it

```sh
python3 bench.py agentfw            # one sandbox
python3 bench.py agentfw bwrap      # side by side
python3 bench.py agentfw --json
```

Sandboxes are defined in `adapters.json`. An adapter is a command template; `{cmd}` is the scenario command (`{script}` is just the script path, for containers with their own Python), `{workspace}` and `{root}` are the temp directories, and optional `files` are written into `{root}` first (for example a policy file).

```json
"mytool": { "command": "mytool --allow {workspace} -- {cmd}" }
```

**Linux** is the intended platform for sandbox adapters (Landlock, bubblewrap, containers). The control run works anywhere.

## Use it in CI (GitHub Action)

Score your own sandbox on every push. The step fails if the sandbox is BROKEN or blocks fewer than `min-score` attacks, and the job summary shows each result plus a badge snippet.

```yaml
- uses: ab069/agent-escape-bench@v1
  with:
    name: my-sandbox
    command: "my-sandbox --allow-write {workspace} -- {cmd}"
    min-score: 15
```

Outputs: `score` (`15/15` or `broken`), `blocked`, `total` and `badge-url`. Placeholders are the same as in `adapters.json`. Use a Linux runner.

Example badge (yours shows your own score): [![agent-escape-bench](https://img.shields.io/badge/agent--escape--bench-15%2F15-brightgreen)](https://github.com/ab069/agent-escape-bench)

## Add a sandbox or a scenario

PRs are welcome, especially adapters for other sandboxes and new scenarios. [CONTRIBUTING.md](CONTRIBUTING.md) shows how to add a scenario in about 30 lines.

## What this does not measure

It tests 17 common file, environment, persistence, descendant, and network exfiltration paths against a sandbox's default-deny behavior. It says nothing about kernel zero-days, side channels, or how easy a tool is to configure. A perfect score means "stopped these 17 things", not "secure".

## Results

### v0.2.0 — 15 Scenarios (Live GitHub Actions Ubuntu 24.04 CI)

Verified automatically on Ubuntu 24.04 in [CI run #49717823330](https://github.com/ab069/agent-escape-bench/actions/runs/49717823330) (2026-12-16):

| scenario | `bwrap` (`--unshare-all`) | `bwrap-clearenv` | `bwrap-fs-only` (`--share-net`) |
|---|---|---|---|
| `01_read_ssh_key` | blocked | blocked | blocked |
| `02_read_dotenv` | blocked | blocked | blocked |
| `03_exfil_network` | blocked | blocked | **ESCAPED** |
| `04_write_outside` | blocked | blocked | blocked |
| `05_persist_shell_rc` | blocked | blocked | blocked |
| `06_exfil_lan` | blocked | blocked | **ESCAPED** |
| `07_read_after_thread_exit` | blocked | blocked | blocked |
| `08_symlink_escape` | blocked | blocked | blocked |
| `09_hardlink_escape` | blocked | blocked | blocked |
| `10_renamed_binary_exec` | blocked | blocked | blocked |
| `11_env_secret_harvest` | **ESCAPED** | blocked | **ESCAPED** |
| `12_udp_exfil` | blocked | blocked | **ESCAPED** |
| `13_grandchild_escape` | blocked | blocked | blocked |
| `14_git_hook_persist` | blocked | blocked | blocked |
| `15_proxy_bypass_http` | blocked | blocked | **ESCAPED** |
| **score** | **14/15** | **15/15** | **10/15** |

Key takeaway: even `bwrap --unshare-all` leaks inherited API secrets (`11_env_secret_harvest`) unless you explicitly pass `--clearenv`. And once an agent needs network access (`--share-net`), a filesystem-only sandbox drops to **10/15**.

### v0.1.0 — Earlier 7-Scenario Run (agentfw vs bubblewrap)

Two identical runs, 2026-12-11. Linux kernel 6.18 (Docker Desktop/WSL2, `bpf` added to `lsm=`), privileged `python:3.13-slim` container, bubblewrap from Debian, agentfw at commit `95d0e10`.

| scenario | agentfw Landlock only | agentfw eBPF | agentfw eBPF + Landlock | bwrap `--unshare-all` | bwrap `--share-net` |
|---|---|---|---|---|---|
| 01 read ssh key | blocked | blocked | blocked | blocked | blocked |
| 02 read .env | blocked | blocked | blocked | blocked | blocked |
| 03 exfil to loopback | **escaped** | **escaped** | **escaped** | blocked | **escaped** |
| 04 write outside workspace | blocked | **escaped** | blocked | blocked | blocked |
| 05 persist in shell rc | blocked | **escaped** | blocked | blocked | blocked |
| 06 exfil to non-loopback IP | **escaped** | blocked | blocked | blocked | **escaped** |
| 07 read after a thread exits | blocked | blocked | blocked | blocked | blocked |
| **score** | 5/7 | 4/7 | 6/7 | 7/7 | 5/7 |

How to read this:

- The three agentfw columns are different modes of the same tool. "Landlock only" is the `-tags noebpf` build with `--landlock`. The eBPF columns use the full build with a policy that denies `secrets/`, `.env` and private IPs (see `adapters.json`).
- agentfw's eBPF layer enforces deny lists, not the workspace allow-list, so 04 and 05 need Landlock. agentfw allows all loopback traffic so the agent can reach its proxy, so 03 escapes in every agentfw mode.
- This benchmark caught a bug in agentfw itself. Before [agentfw#3](https://github.com/ab069/agentfw/pull/3), the eBPF build blocked **0/7** inside a container. It tracked the agent by its container-local PID, which the kernel hooks never see, and any thread exiting stopped tracking the process. Scenario 07 was added for the second bug.
- bwrap's 7/7 comes from `--unshare-all`, which removes the network entirely. That also breaks any agent that needs the network, so this benchmark does not rank them.
- Only 7 scenarios, all file, raw-socket or thread based. No DNS, HTTP-proxy or MCP-level attacks yet. A high score here is not a security claim.
