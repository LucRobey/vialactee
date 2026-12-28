"""The Git locks (tools/locks.py, .githooks/, .claude/hooks/guard.py), tried with real commits and pushes on a small
throwaway repository."""
import importlib.util
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
ENTRY = "work_history/2027-01-01_try.md"


class Repository:
    """An online repository with `january` and `main`, and a copy of it where the locks are on."""

    def __init__(self, folder):
        self.folder, self.online = folder / "copy", folder / "online.git"
        self.env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        self.env["PATH"] = os.pathsep.join([str(Path(sys.executable).parent), self.env["PATH"]])
        self.env |= {f"GIT_{who}_{what}": "try@example.invalid" for who in ("AUTHOR", "COMMITTER") for what in ("NAME", "EMAIL")}
        if self.folder.exists():
            return
        self.folder.mkdir()
        self.git("init", "-q", "--bare", str(self.online))
        self.git("init", "-q", "-b", "january")
        for name in ("tools/locks.py", ".githooks/pre-commit", ".githooks/pre-push", ".gitattributes"):
            (self.folder / name).parent.mkdir(exist_ok=True)
            shutil.copy(ROOT / name, self.folder / name)
        self.write("pytest.ini", "[pytest]\nmarkers =\n    speed: x\n    benchmark: x\n")
        self.write("tests/governance/test_rules.py", "def test_rules():\n    pass\n")
        self.write("tests/test_all.py", "def test_all():\n    pass\n")
        for args in (("add", "."), ("commit", "-qm", "start"), ("branch", "main"), ("remote", "add", "origin", "../online.git"),
                     ("push", "-q", "origin", "january", "main"), ("config", "core.hooksPath", ".githooks"),
                     ("switch", "-qc", "try")):
            assert self.git(*args) == "", args

    def git(self, *args):
        """What the command says when it is refused, else nothing."""
        run = subprocess.run(["git", *args], cwd=self.folder, env=self.env, capture_output=True, text=True,
                             encoding="utf-8", errors="replace")
        self.said = run.stderr
        return run.stderr or "refused without a word" if run.returncode else ""

    def write(self, name, text):
        (self.folder / name).parent.mkdir(parents=True, exist_ok=True)
        (self.folder / name).write_text(text, encoding="utf-8")

    def commit(self, name, text):
        self.write(name, text)
        self.git("add", name)
        return self.git("commit", "-qm", "try")


@pytest.fixture(scope="module")
def first(tmp_path_factory):
    return Repository(tmp_path_factory.mktemp("locks"))


@pytest.fixture
def repo(first, tmp_path):
    shutil.copytree(first.folder.parent, tmp_path, dirs_exist_ok=True)
    return Repository(tmp_path)


def test_a_commit_on_january_or_main_is_refused(repo):
    for branch in ("january", "main"):
        repo.git("switch", "-q", branch)
        assert f"no commit directly on {branch}" in repo.commit("notes.txt", branch)
        repo.git("reset", "-q")


@pytest.mark.parametrize("code, says", [("def f():\n    return missing\n", "F821"), ("def f(:\n", "yntax"), ("x = 1\n", None)])
def test_code_that_cannot_run_is_refused(repo, code, says):
    pytest.importorskip("ruff", reason="the linter is not installed") if not shutil.which("ruff") else None
    refused = repo.commit("new.py", code)
    assert says in refused if says else refused == ""


def test_a_push_to_january_or_main_is_refused(repo):
    assert repo.commit(ENTRY, "x") == ""
    for branch in ("january", "main"):
        assert f"no push to {branch}" in repo.git("push", "origin", f"try:{branch}")


def test_a_branch_without_work_history_is_refused(repo):
    assert repo.commit("new.py", "x = 1\n") == ""
    assert "no work_history entry" in repo.git("push", "origin", "try")


def test_a_failing_test_is_refused_and_a_slow_computer_is_not(repo):
    repo.commit(ENTRY, "x")
    repo.commit("tests/test_fast.py", "import pytest\n\n@pytest.mark.speed\ndef test_fast():\n    assert False\n")
    assert repo.git("push", "origin", "try") == "" and "running the tests" in repo.said
    repo.commit(ENTRY, "the hash of the commit")                    # after a success, documents alone are quick
    assert repo.git("push", "origin", "try") == "" and "documents only" in repo.said
    repo.commit("tests/test_all.py", "def test_all():\n    assert False\n")
    assert "the tests failed" in repo.git("push", "origin", "try")


def test_the_tests_run_on_what_is_pushed(repo):
    repo.commit(ENTRY, "x")
    repo.git("switch", "-qc", "other", "january")
    assert "switch to it, then push" in repo.git("push", "origin", "try")


def test_tags_old_branches_and_deleted_branches_pass(repo):
    repo.git("tag", "v1")
    for args in (("v1",), ("try",), ("--delete", "try")):           # `try` has nothing new yet
        assert repo.git("push", "origin", *args) == ""


def test_a_worktree_has_the_same_locks(repo, tmp_path):
    assert repo.git("worktree", "add", "-q", str(tmp_path / "tree"), "main") == ""
    repo.folder = tmp_path / "tree"
    assert "no commit directly on main" in repo.commit("notes.txt", "x")


@pytest.fixture(scope="module")
def guard():
    spec = importlib.util.spec_from_file_location("lock_guard", ROOT / ".claude/hooks/guard.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REFUSED = ["gh pr merge 3 --merge", "gh api -X PUT repos/o/r/pulls/3/merge", "git push --force", "git push -f origin try", "git reset --hard",
           "git clean -fd", "git branch -D try", "git checkout .", "git checkout -- .", "git restore .",
           "git add x && git commit --no-verify -m x", "git commit -nm x", "git push origin --delete try", "git push origin :try",
           "git config --unset core.hooksPath", "git -c core.hooksPath=/dev/null commit -m x"]
ALLOWED = ["git merge origin/january", "git switch january && git merge --ff-only origin/january", "git merge --abort",
           "git merge-base a b", "git push -u origin try", "git commit -m 'no --no-verify, no reset --hard, no merge'",
           "git config core.hooksPath .githooks", "git config core.hooksPath .githooks && git push", "git config core.hooksPath",
           "gh pr view 3 --json mergeable", "git log --merges", "grep -rn hooksPath docs", "git commit -am x", "git branch -d try",
           "git push origin try && git branch -f old try", "git clone --no-checkout . ../copy", "git clean -n; rm -f x"]


@pytest.mark.parametrize("command", REFUSED)
def test_claude_is_refused(guard, first, command):
    assert guard.refuse_command(command, str(first.folder))


@pytest.mark.parametrize("command", ALLOWED)
def test_claude_is_allowed(guard, first, command):
    assert guard.refuse_command(command, str(first.folder)) is None


def test_claude_turns_the_locks_on_before_it_commits(guard, repo):
    repo.git("config", "--unset", "core.hooksPath")
    assert "the locks are off" in guard.refuse_command("git commit -m x", str(repo.folder))
    assert guard.refuse_command("git status", str(repo.folder)) is None
    shutil.rmtree(repo.folder / ".githooks")                         # an older version of the project has no locks
    assert guard.refuse_command("git commit -m x", str(repo.folder)) is None
