"""claude/vscode-team-list/team_list.py が、チケットのファイルから、ステータスと利用者待ちを読み、
会話の記録のファイルから、最終更新時刻を読むテスト。

仕様は docs/specs/team_list.py.md。(ADR 0200-1・0201-3)
一時フォルダのファイルを読むので medium。
実行(この階層で): python -m unittest tests/medium_test_team_list.py
"""
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import team_list
import transcripts


def ticket(status="実装中", waiting="- 利用者待ち: なし"):
    return f"# 0200-x 題\n\nステータス: {status}\nPC: PC\n\n## 進捗\n\n{waiting}\n- [ ] 1. a\n"


class チケットの読み方(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def write(self, base: str, name: str, text: str):
        path = self.root / base / "docs" / "tasks" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, task, base="repo"):
        return team_list.read_ticket(task, str(self.root / base))

    def test_SEのcwdのチケットから_ステータスと利用者待ちを読む_リンクは除く(self):
        self.write("worktree", "0200-x.md", ticket(waiting="- 利用者待ち: 画面の確かめ [PL](#local_abc)"))
        self.write("repo", "0200-x.md", ticket(status="別のチケット"))
        self.assertEqual(self.read("0200-x", base="worktree"), ("実装中", "画面の確かめ"))

    def test_利用者待ちがなしなら空(self):
        self.write("worktree", "0200-x.md", ticket())
        self.assertEqual(self.read("0200-x", base="worktree"), ("実装中", ""))

    def test_リンクだけの利用者待ちは空にならず_リンクを除いた文が残る(self):
        self.write("worktree", "0200-x.md", ticket(waiting="- 利用者待ち: [PL](#local_a) 返事"))
        self.assertEqual(self.read("0200-x", base="worktree")[1], "返事")

    def test_SEが無ければ_リポジトリのパスの下のチケットを読む(self):
        self.write("repo", "0200-x.md", ticket(status="実装レビュー中"))
        self.assertEqual(self.read("0200-x"), ("実装レビュー中", ""))

    def test_番号の無いタスク名は_4桁の番号付きの1つだけ合うファイルを読む(self):
        self.write("repo", "0200-x.md", ticket(status="設計中"))
        self.assertEqual(self.read("x"), ("設計中", ""))

    def test_合うファイルが2つなら読まない(self):
        self.write("repo", "0200-x.md", ticket())
        self.write("repo", "0201-x.md", ticket())
        self.assertEqual(self.read("x"), ("", ""))

    def test_チケットが無いか_行が無ければ空(self):
        self.assertEqual(self.read("0200-x"), ("", ""))
        self.write("repo", "0200-x.md", "# 題\n")
        self.assertEqual(self.read("0200-x"), ("", ""))

    def test_パスの区切りを含むタスク名のチケットは読まない(self):
        self.write("repo", "0200-x.md", ticket())
        self.assertEqual(self.read("../tasks/0200-x"), ("", ""))


class 会話の記録(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.projects = Path(folder.name)

    def write(self, name: str, seconds: float = 1_700_000_000) -> str:
        path = self.projects / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}\n", encoding="utf-8")
        os.utime(path, (seconds, seconds))
        return str(path)

    def test_フォルダの下の記録を_会話のidから全部引く(self):
        a = self.write("proj-a/abc-123.jsonl")
        b = self.write("proj-b/abc-123.jsonl")
        c = self.write("proj-b/def.jsonl")
        self.write("proj-b/def.txt")
        self.write("proj-b/sub/ghi.jsonl")
        found = transcripts.find_transcripts(self.projects)
        self.assertEqual({key: sorted(paths) for key, paths in found.items()}, {"abc-123": [a, b], "def": [c]})

    def test_フォルダが無ければ空(self):
        self.assertEqual(transcripts.find_transcripts(self.projects / "no-such-folder"), {})

    def test_最終更新時刻を_ミリ秒で返す_いくつかあれば一番新しい時刻(self):
        a = self.write("proj-a/abc.jsonl", 1_700_000_000.5)
        b = self.write("proj-b/abc.jsonl", 1_700_000_100)
        self.assertEqual(team_list.read_updated([a]), 1_700_000_000_500)
        self.assertEqual(team_list.read_updated([a, b]), 1_700_000_100_000)

    def test_記録が無いか_読めなければnull(self):
        self.assertIsNone(team_list.read_updated([]))
        self.assertIsNone(team_list.read_updated([str(self.projects / "none.jsonl")]))

    def test_CLAUDE_CONFIG_DIRがあれば_その下のprojectsを読む(self):
        path = self.write("config/projects/p/abc.jsonl")
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.projects / "config")}):
            self.assertEqual(transcripts.find_transcripts(), {"abc": [path]})

    def test_CLAUDE_CONFIG_DIRが無ければ_ホームの下の_claudeのprojectsを読む(self):
        path = self.write("home/.claude/projects/p/abc.jsonl")
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(Path, "home", return_value=self.projects / "home"):
            self.assertEqual(transcripts.find_transcripts(), {"abc": [path]})


if __name__ == "__main__":
    unittest.main()
