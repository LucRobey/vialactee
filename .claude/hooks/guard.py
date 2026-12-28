"""Claude Code hook: refuse merges, destructive Git and skipped locks.

Exit code 2 refuses the action and tells Claude why. It stops mistakes, not a determined agent. The other locks are in
tools/locks.py; they also stop a merge made on this computer, because nothing can be pushed to `january` or `main`.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

GIT = r"\bgit(?:\.exe)?(?:\s+-[cC]\s+\S+|\s+--\S+)*\s+"
TURN_ON = "the locks are off in this copy. Run this, then try again: git config core.hooksPath .githooks"
REST = r"[^;&|\n]*"                                                       # the same command, not the next one
DESTRUCTIVE = {                                                          # from the git-guardrails-claude-code skill
    rf"push\b{REST}(\s--force\b|\s--force-with-lease\b|\s-f\b|\s\+\S)": "a force push",
    rf"reset\b{REST}\s--hard\b": "reset --hard",
    rf"clean\b{REST}\s-[a-zA-Z]*f": "clean -f",
    rf"branch\b{REST}\s-D\b": "branch -D",
    r"checkout\s+(--\s+)?\.(?=\s|$|[;&|])": "checkout .",
    rf"restore\b{REST}\s\.(?=\s|$|[;&|])": "restore .",
}


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd or None, capture_output=True, text=True).stdout.strip()


def locks_are_off(cwd):
    """This copy has the locks, and Git does not use them. An older version of the project has none."""
    folder = git(cwd, "rev-parse", "--show-toplevel")
    return bool(folder) and (Path(folder) / ".githooks/pre-push").is_file() and not git(cwd, "config", "core.hooksPath")


def refuse_command(command, cwd):
    """Return why the command is refused, or None."""
    bare = re.sub(r"'[^']*'|\"[^\"]*\"", "''", command)                  # ignore the words inside messages
    for pattern, name in DESTRUCTIVE.items():
        if re.search(GIT + pattern, bare):
            return f"{name} destroys work"
    if re.search(r"\bgh\b.*\bpr\b.*\bmerge\b", bare) or re.search(
            r"\bgh\b.*\bapi\b.*(/merge\b|mergePullRequest|enablePullRequestAutoMerge)", command, re.S):
        return "only the owner merges a pull request"
    if re.search(GIT + REST + r"--no-verify\b", bare) or re.search(
            GIT + rf"commit\b{REST}\s-[a-zA-Z]*n", bare):
        return "skipping the hooks turns the locks off"
    if re.search(GIT + rf"push\b{REST}(\s--delete\b|\s-d\b|\s:\S)", bare):
        return "it deletes a branch online"
    if re.search(GIT + REST + r"core\.hookspath", bare, re.I):
        if not re.search(r"core\.hooksPath \.githooks(?=\s|$|[;&|])", bare) and not re.search(
                r"--get\s+core\.hookspath|config\s+core\.hookspath\s*($|[;&|\n])", bare, re.I):
            return "it changes where the locks live"
    elif re.search(GIT + r"(commit|push)\b", bare) and locks_are_off(cwd):
        return TURN_ON
    return None


def main():
    data = json.load(sys.stdin)
    command = (data.get("tool_input") or {}).get("command") or ""
    merges = data.get("tool_name", "").startswith("mcp__")
    reason = "only the owner merges a pull request" if merges else refuse_command(command, data.get("cwd"))
    if reason:
        print(f"REFUSED: {reason}." + (" Do not work around this: tell the owner." if reason != TURN_ON else ""), file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
