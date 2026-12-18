"""claude/vscode-team-list/team_list.py が、チケットのファイルから、ステータスと利用者待ちを読むテスト。

仕様は docs/specs/team_list.py.md。(ADR 0200-1)
一時フォルダのチケットを読むので medium。
実行(この階層で): python -m unittest tests/medium_test_team_list.py
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import team_list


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

    def read(self, task, se_cwd=None, folder="repo"):
        return team_list.ticket_reader(str(self.root / folder))(
            task, str(self.root / se_cwd) if se_cwd else None)

    def test_SEのcwdのチケットから_ステータスと利用者待ちを読む_リンクは除く(self):
        self.write("worktree", "0200-x.md", ticket(waiting="- 利用者待ち: 画面の確かめ [PL](#local_abc)"))
        self.write("repo", "0200-x.md", ticket(status="別のチケット"))
        self.assertEqual(self.read("0200-x", se_cwd="worktree"), ("実装中", "画面の確かめ"))

    def test_利用者待ちがなしなら空(self):
        self.write("worktree", "0200-x.md", ticket())
        self.assertEqual(self.read("0200-x", se_cwd="worktree"), ("実装中", ""))

    def test_リンクだけの利用者待ちは空にならず_リンクを除いた文が残る(self):
        self.write("worktree", "0200-x.md", ticket(waiting="- 利用者待ち: [PL](#local_a) 返事"))
        self.assertEqual(self.read("0200-x", se_cwd="worktree")[1], "返事")

    def test_SEが無ければ_引数のフォルダの下のチケットを読む(self):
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


if __name__ == "__main__":
    unittest.main()
