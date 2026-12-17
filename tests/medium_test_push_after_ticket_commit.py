"""claude/hooks/push_after_ticket_commit.py が、本物の git で、チケットをコミットした作業ブランチを push するテスト。

仕様は docs/specs/push_after_ticket_commit.py.md。
一時フォルダに裸のリモートと clone と clone の中の作業ブランチの worktree を作り、フックを別のプロセスで走らせるので、medium。
実行(この階層で): python -m unittest tests/medium_test_push_after_ticket_commit.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

SCRIPT = helpers.HOOKS / "push_after_ticket_commit.py"
TICKET = "# 0001-x\n\nステータス: 実装中\n"
BRANCH = "claude/w"


class チケットをコミットした作業ブランチを本物のgitでpushする(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.env, self.remote, self.main = helpers.make_remote_and_clone(Path(self.tmp.name), "main")
        self.git(self.main, "commit", "--allow-empty", "-m", "first", date="2020-01-01T00:00:00")
        self.git(self.main, "push", "origin", "main")
        # 作業ブランチの worktree は、main のチェックアウトの中の .claude/worktrees に置く(0120 の形)
        self.tree = self.main / ".claude" / "worktrees" / "w"
        self.git(self.main, "worktree", "add", "-b", BRANCH, str(self.tree))
        (self.tree / "0001-x.md").write_text(TICKET, encoding="utf-8")
        self.git(self.tree, "add", "0001-x.md")

    def tearDown(self):
        self.tmp.cleanup()

    def git(self, cwd, *args, date="2021-01-01T00:00:00"):
        env = dict(self.env, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date)
        return subprocess.run(["git", *args], cwd=cwd, env=env, check=True, capture_output=True,
                              encoding="utf-8").stdout.strip()

    def run_hook(self, command, cwd):
        event = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
        done = helpers.run_script(SCRIPT, event=event, env=self.env, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr.decode("utf-8"))
        out = done.stdout.decode("utf-8")
        return json.loads(out)["hookSpecificOutput"]["additionalContext"] if out else None

    def remote_head(self, branch):
        return self.git(self.remote, "rev-parse", f"refs/heads/{branch}")

    def test_cdで作業ブランチのworktreeの直下に移ってチケットをコミットした後に作業ブランチをpushする(self):
        main_before = self.remote_head("main")
        self.git(self.tree, "commit", "-q", "-m", "y")
        message = self.run_hook("cd .. && git commit -q -m y", self.tree)
        self.assertEqual(self.remote_head(BRANCH), self.git(self.tree, "rev-parse", "HEAD"))
        self.assertEqual(self.remote_head("main"), main_before)
        self.assertEqual(message, f"チケットのコミットを origin/{BRANCH} へ push した。")

    def test_pushするものが無いときはpushしたと知らせない(self):
        self.git(self.tree, "commit", "-q", "-m", "y")
        self.run_hook("git commit -q -m y", self.tree)
        message = self.run_hook("git commit -q -m y", self.tree)
        self.assertEqual(message, f"チケットのコミットを push しなかった。{self.tree} の {BRANCH} に、"
                                  f"origin/{BRANCH} へ送るコミットが無い。")


if __name__ == "__main__":
    unittest.main()
