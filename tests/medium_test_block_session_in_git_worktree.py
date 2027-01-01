"""claude/hooks/block_session_in_git_worktree.py が、git で作った worktree でのセッションの開始を止めるテスト。

仕様は docs/specs/block_session_in_git_worktree.py.md。
一時フォルダに .claude.json と .git を書いて読ませるので、medium。git は走らせない。
実行(この階層で): python -m unittest discover -s tests -p "*test_*.py"
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

bsgw = helpers.load_hook("block_session_in_git_worktree")


class gitのworktreeでのセッションの開始(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.home / "config"),
                                           "HOME": str(self.home), "USERPROFILE": str(self.home)})
        env.start()
        self.addCleanup(env.stop)
        (self.home / "config").mkdir()
        self.repo = self.home / "repo"
        (self.repo / ".git").mkdir(parents=True)
        self.worktree = self.make_git_file("wt", self.repo / ".git" / "worktrees" / "wt")
        self.trust({self.repo.as_posix(): {"hasTrustDialogAccepted": True}})

    def make_git_file(self, name, gitdir):
        """中に sub フォルダのある、.git のファイルが gitdir を指すフォルダを作る。"""
        folder = self.home / name
        (folder / "sub").mkdir(parents=True)
        (folder / ".git").write_text(f"gitdir: {gitdir.as_posix()}\n", encoding="utf-8")
        return folder

    def write_config(self, text):
        (self.home / "config" / ".claude.json").write_text(text, encoding="utf-8")

    def trust(self, projects):
        self.write_config(json.dumps({"projects": projects}))

    def run_hook(self, **tool_input):
        event = {"tool_name": "mcp__ccd_session__start_session", "tool_input": tool_input}
        return helpers.run_main(bsgw.main, json.dumps(event).encode("utf-8"))

    def assert_passes(self, **tool_input):
        self.assertEqual(self.run_hook(**tool_input), (0, "", ""))

    def assert_blocks(self, **tool_input):
        code, out, err = self.run_hook(**tool_input)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("cwd を渡さないか、リポジトリ本体のフォルダを cwd にして、"
                      "start_session の use_worktree: true でアプリに作らせ", err)

    def test_信頼の記録の無いgitのworktreeではuse_worktreeの値に関わらず止めてアプリに作らせるよう返す(self):
        for cwd in (str(self.worktree), str(self.worktree / "sub"), "~/wt"):
            for option in ({}, {"use_worktree": True}, {"use_worktree": False}):
                with self.subTest(cwd=cwd, option=option):
                    self.assert_blocks(cwd=cwd, **option)
        self.trust({self.worktree.as_posix(): {"hasTrustDialogAccepted": False}})
        self.assert_blocks(cwd=str(self.worktree))

    def test_信頼の記録がtrueのworktreeでは止めない(self):
        for recorded in (self.worktree.as_posix(), str(self.worktree)):
            self.trust({recorded: {"hasTrustDialogAccepted": True}})
            for cwd in (str(self.worktree), self.worktree.as_posix(), str(self.worktree / "sub")):
                with self.subTest(recorded=recorded, cwd=cwd):
                    self.assert_passes(cwd=cwd, use_worktree=False)

    def test_リポジトリ本体とサブモジュールとgitの外のフォルダでは止めない(self):
        self.trust({})
        submodule = self.make_git_file("submodule", self.repo / ".git" / "modules" / "submodule")
        outside = self.home / "outside"
        outside.mkdir()
        for cwd in (self.repo, submodule, outside):
            with self.subTest(cwd=cwd):
                self.assert_passes(cwd=str(cwd))

    def test_cwdが無いときとこのPCの外で開始するときは止めない(self):
        self.assert_passes(use_worktree=True)
        self.assert_passes(cwd=str(self.worktree), host="devbox")
        self.assert_passes(cwd=str(self.worktree), target="cloud")
        self.assert_blocks(cwd=str(self.worktree), target="local")

    def test_信頼の記録を読めなければ止めない(self):
        for text in ("{", "[]", "{}", '{"projects": []}'):
            with self.subTest(text=text):
                self.write_config(text)
                self.assert_passes(cwd=str(self.worktree))
        (self.home / "config" / ".claude.json").unlink()
        self.assert_passes(cwd=str(self.worktree))


if __name__ == "__main__":
    unittest.main()
