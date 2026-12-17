"""claude/ の下の全部のファイル(誰にでも寄与するファイル。利用者にだけ寄与するファイルは、このリポジトリに無い)に、利用者にだけ当てはまる文が無いテスト。

(ADR 0189-1)
実行(この階層で): python -m unittest discover -s tests
"""
import re
import unittest
from pathlib import Path

CLAUDE = Path(__file__).resolve().parents[1] / "claude"

OWNER_WORDS = re.compile(r"small-chestnut|利用者しか使わない|所有|フォーク|コラボレーター|かんばん|kanban|Notion")
# 利用者が管理者相当かで振る舞いを分ける文は、このフックと規則のファイルにだけ置く
ADMIN_FILES = ("hooks/admin_repo_rules.md", "hooks/load_admin_repo_rules.py")
ADMIN_WORD = "管理者"
SUFFIXES = {".md", ".py", ".json", ".yml", ".yaml", ".txt", ".ps1", ".sh"}


def shared_files() -> list[tuple[str, str]]:
    """claude/ の下のテキストのファイルの (claude/ からのパス, 中身)。"""
    found = []
    for path in sorted(CLAUDE.rglob("*")):
        rel = path.relative_to(CLAUDE).as_posix()
        if not path.is_file() or path.suffix not in SUFFIXES or "__pycache__" in path.parts:
            continue
        found.append((rel, path.read_text(encoding="utf-8")))
    return found


class 誰にでも寄与するファイル(unittest.TestCase):
    def test_利用者にだけ当てはまる語が無い(self):
        files = shared_files()
        self.assertTrue(files)
        for rel, text in files:
            with self.subTest(file=rel):
                self.assertEqual(OWNER_WORDS.findall(text), [])

    def test_管理者の語は管理者相当を判定するフックと規則のファイルにだけある(self):
        for rel, text in shared_files():
            if rel in ADMIN_FILES:
                continue
            with self.subTest(file=rel):
                self.assertNotIn(ADMIN_WORD, text)

    def test_管理者相当を判定するフックと規則のファイルがある(self):
        for rel in ADMIN_FILES:
            with self.subTest(file=rel):
                self.assertTrue((CLAUDE / rel).is_file())


if __name__ == "__main__":
    unittest.main()
