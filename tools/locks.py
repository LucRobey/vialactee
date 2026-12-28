"""The Git locks: what is refused before a commit and before a push.

    git config core.hooksPath .githooks     turn them on in this copy (--unset core.hooksPath turns them off)
    python tools/locks.py                   run the tests of the push lock now; the next push is then quick

Before a commit: not on `january` or `main`, no broken syntax, no unknown name in the Python files.
Before a push: not to `january` or `main`, a work_history entry on the branch, and the tests pass. The tests marked
`speed` stay out: they depend on how busy the computer is.
"""
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PROTECTED = ("january", "main")
ENTRY = re.compile(r"work_history/\d{4}-\d\d-\d\d_.+\.md")
DOCS = re.compile(r"((work_history|docs|\.agents)/.+|README)\.md")      # only tests/governance reads these
LONGEST_S = 30 * 60                                                     # the tests can hang when the computer sleeps
LINT_RULES = "E9,F821"                                                  # broken syntax, unknown name


def git(*args):
    return subprocess.run(["git", "-c", "core.quotePath=false", *args], cwd=ROOT, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def lines(*args):
    return git(*args).stdout.splitlines()


def python_with(*modules):
    """The first Python that has these modules: this copy's, the main folder's (a worktree has none), the current one."""
    main_folder = (ROOT / git("rev-parse", "--git-common-dir").stdout.strip()).resolve().parent
    found = [folder / ".venv" / name for folder in (ROOT, main_folder)
             for name in ("Scripts/python.exe", "bin/python")]
    for python in [*(p for p in found if p.exists()), sys.executable]:
        if subprocess.run([str(python), "-c", "import " + ", ".join(modules)], capture_output=True).returncode == 0:
            return str(python)
    return None


def commit_problems():
    branch = git("branch", "--show-current").stdout.strip()
    if branch in PROTECTED:
        return [f"no commit directly on {branch}. Create a branch (git switch -c <name>), then open a pull request"]
    staged = lines("diff", "--cached", "--name-only", "--diff-filter=d", "--", "*.py")
    if not staged:
        return []
    python = python_with("ruff")
    ruff = [python, "-m", "ruff"] if python else [shutil.which("ruff")]
    if not ruff[0]:
        return ["the linter is not installed: python -m pip install ruff"]
    run = subprocess.run([*ruff, "check", "--isolated", "--select", LINT_RULES, "--quiet", "--output-format", "concise",
                          *staged], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (run.stdout + run.stderr).splitlines() if run.returncode else []


def base_of(commit):
    """Where the branch left the nearest of the protected branches."""
    known = [f"refs/remotes/origin/{name}" for name in PROTECTED
             if git("rev-parse", "-q", "--verify", f"refs/remotes/origin/{name}").returncode == 0]
    if not known:
        return None
    nearest = min(known, key=lambda ref: int(git("rev-list", "--count", f"{ref}..{commit}").stdout))
    return git("merge-base", nearest, commit).stdout.strip() or None


def tests_problem(commit, base):
    """Runs the tests on this folder. A change of documents only, since `january` or since the last success, needs
    tests/governance alone."""
    done = ROOT / git("rev-parse", "--git-path", "locks-tested").stdout.strip()
    tested = done.read_text().strip() if done.exists() else None
    documents_only = any(ref and git("cat-file", "-e", ref).returncode == 0
                         and all(DOCS.fullmatch(name) for name in lines("diff", "--name-only", "--no-renames", ref, commit))
                         for ref in (base, tested))
    python = python_with("pytest", "numpy", "scipy", "soundfile")
    if not python:
        return "no Python here can run the tests: python -m pip install -r requirements-dev.txt"
    unsaved = lines("status", "--porcelain")
    if unsaved:
        print(f"note: the tests also see {len(unsaved)} change(s) that are not in the commit", file=sys.stderr)
    print("documents only: about 15 seconds" if documents_only else "running the tests, 3 to 5 minutes",
          file=sys.stderr, flush=True)
    # Inside a hook, Git sets variables that would confuse the tests that use Git themselves.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    try:
        run = subprocess.run([python, "-m", "pytest", "-q", "-m", "not benchmark and not speed",
                              *(["tests/governance"] if documents_only else [])], cwd=ROOT, env=env,
                             stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                             errors="replace", timeout=LONGEST_S)
    except subprocess.TimeoutExpired:
        return f"the tests did not end in {LONGEST_S // 60} minutes. Did the computer sleep? Push again"
    if run.returncode:
        return "the tests failed:\n" + (run.stdout + run.stderr)[-3000:]
    if not any(not line.startswith("??") for line in unsaved):
        done.write_text(commit)
    return None


def push_problems(pushed):
    for local, commit, remote, _ in (line.split() for line in pushed):
        name = remote.removeprefix("refs/heads/")
        if name in PROTECTED:
            return [f"no push to {name}. Push your branch, open a pull request, and the owner merges it"]
        if name == remote or not commit.strip("0"):
            continue                                                    # a tag, or a branch deleted online
        base = base_of(commit)
        if base == commit:
            continue                                                    # nothing new on this branch
        if base and not any(ENTRY.fullmatch(name) for name in lines("diff", "--name-only", "--diff-filter=d", base, commit)):
            return ["no work_history entry on this branch: copy work_history/TEMPLATE.md, fill it and commit it"]
        if commit != git("rev-parse", "HEAD").stdout.strip():
            return [f"the tests run on this folder, which is not on {local}: switch to it, then push"]
        if problem := tests_problem(commit, base):
            return [problem]
    return []


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else ""
    if mode == "--commit":
        problems = commit_problems()
    elif mode == "--push":
        problems = push_problems(sys.stdin.read().splitlines())
    else:
        head = git("rev-parse", "HEAD").stdout.strip()
        problems = [p for p in [tests_problem(head, base_of(head))] if p]
    for problem in problems:
        print(f"REFUSED: {problem}", file=sys.stderr)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
