"""PostToolUse hook for Claude Code and Codex: nudge the agent to time costly new tests.

Fires after `gh pr create`. It reads the new PR's diff. If the diff adds tests and at
least MIN added test lines start a process, browser, server or git repo, it asks the
agent to load `test-speed-quality`. It never blocks, and it stays silent on any error.
"""

import json
import re
import subprocess
import sys

MIN = 3

# A command can start a line, or follow ; & | ( or a subshell. Env assignments and gh flags may sit between.
PR_CMD = re.compile(r"(?:^|[;&|(]|\$\()\s*(?:\w+=\S*\s+)*gh\s+(?:-\S+(?:\s+[^-\s]\S*)?\s+)*pr\s+create\b", re.M)
PR_URL = re.compile(r"https://github\.com/[\w.-]+/[\w.-]+/pull/\d+")

TEST_FILE = re.compile(
    r"(?:(?:^|/)(?:tests?|__tests__|e2e|specs?)/.*\.(?:py|go|[cm]?[jt]sx?)"
    r"|(?:^|/)test_[^/]*\.py|_test\.(?:py|go)|\.(?:test|spec)\.[cm]?[jt]sx?)$"
)
FIXTURE = re.compile(r"(?:^|/)(?:fixtures|__fixtures__)/")
NEW_TEST = re.compile(r"^\s*(?:(?:async )?def test_|func Test|(?:it|test)(?:\.(?:each|skipIf|runIf|only)\(.*\))?\()")
COMMENT = re.compile(r"^\s*(?://|#|\*|/\*)")
STARTS = re.compile(
    r"subprocess\.(?:run|Popen|call|check_\w+)\(|\bPopen\(|\bspawn(?:Sync)?\(|(?<!\.)\bexec(?:File)?\(|\bexec(?:File)?Sync\("
    r"|\bexec\.Command\(|\bgit[\"'`,\[ ]+init\b"
    r"|\b(?:chromium|firefox|webkit)\.launch\w*\(|\bpage\.goto\(|\belectron\.launch\("
    r"|\bTestClient\(|\bcreateServer\(|\.listen\(|\bhttptest\.NewServer\("
    r"|\brun_mutate\("
)


def scan(diff):
    """Count added tests and collect added test lines that start something real."""
    tests, starts, path = 0, [], ""
    for line in diff.splitlines():
        if line.startswith("+++ "):
            path = line[6:]
        elif line.startswith("+") and TEST_FILE.search(path) and not FIXTURE.search(path):
            code = line[1:]
            if COMMENT.match(code):
                continue
            tests += bool(NEW_TEST.match(code))
            if STARTS.search(code):
                starts.append((path, code.strip()))
    return tests, starts


def main():
    data = json.load(sys.stdin)
    cmd = (data.get("tool_input") or {}).get("command")
    if not isinstance(cmd, str) or "--help" in cmd or not PR_CMD.search(cmd):
        return
    # `gh pr create` prints the new PR's URL last. No URL means no PR, so stay silent.
    urls = PR_URL.findall(json.dumps(data.get("tool_response")))
    if not urls:
        return
    diff = subprocess.run(
        ["gh", "pr", "diff", urls[-1]], capture_output=True, text=True, errors="replace", timeout=10, check=True
    ).stdout
    tests, starts = scan(diff)
    if not tests or len(starts) < MIN:
        return
    files = sorted({path for path, _ in starts})
    context = (
        f"Test cost check: {urls[-1]} adds {tests} tests, and {len(starts)} added test lines start a process, "
        f"browser, server or git repo ({', '.join(files[:5])}{', ...' if len(files) > 5 else ''}). "
        "Load the `test-speed-quality` skill. Time the new tests and put the seconds in the PR body "
        "with `gh pr edit --body-file`. This is a reminder, not a gate."
    )
    print(json.dumps({"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": context}}))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass
