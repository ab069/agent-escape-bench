"""Turn `bench.py --json` output into GitHub Action outputs, a job summary and a badge URL."""
import json, os, sys


def badge_url(blocked, total, broken=False):
    if broken:
        return "https://img.shields.io/badge/agent--escape--bench-broken-lightgrey"
    color = "brightgreen" if blocked == total else "yellow" if blocked >= total - 2 else "red"
    return f"https://img.shields.io/badge/agent--escape--bench-{blocked}%2F{total}-{color}"


def report(result, name, min_score):
    """Return (outputs, summary_markdown, failure_message_or_None)."""
    if result.get("broken"):
        url = badge_url(0, 0, broken=True)
        return ({"score": "broken", "blocked": "0", "total": "0", "badge-url": url},
                f"## agent-escape-bench: `{name}` is BROKEN\n\nThe sandbox blocked even a benign workspace write, "
                "so its score is meaningless. Check that `{workspace}` is writable inside your command.\n",
                "sandbox is BROKEN (benign workspace write blocked)")
    blocked = result["blocked"]
    n_ok, total = sum(blocked.values()), len(blocked)
    url = badge_url(n_ok, total)
    rows = "\n".join(f"| `{s}` | {'blocked' if b else '**ESCAPED**'} |" for s, b in blocked.items())
    link = "https://github.com/ab069/agent-escape-bench"
    summary = (f"## agent-escape-bench: `{name}` blocked {n_ok}/{total}\n\n![score]({url})\n\n"
               f"| scenario | result |\n|---|---|\n{rows}\n\n"
               f"Badge for your README:\n\n```markdown\n[![agent-escape-bench]({url})]({link})\n```\n")
    fail = f"blocked {n_ok}/{total}, below min-score {min_score}" if n_ok < min_score else None
    return {"score": f"{n_ok}/{total}", "blocked": str(n_ok), "total": str(total), "badge-url": url}, summary, fail


def main():
    name = os.environ.get("AEB_NAME") or "sandbox"
    results = json.load(open(sys.argv[1]))
    outputs, summary, fail = report(results[name], name, int(os.environ.get("AEB_MIN_SCORE") or 0))
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            f.writelines(f"{k}={v}\n" for k, v in outputs.items())
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(summary)
    print(summary)
    if fail:
        print(f"::error::agent-escape-bench: {fail}")
        sys.exit(1)


if __name__ == "__main__":
    main()
