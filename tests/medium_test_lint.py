"""scripts/lint.py が、新しく足したマジックナンバー・重複で失敗し、今のコードのままなら成功するテスト。

仕様は docs/specs/lint.py.md。
リポジトリの作業ツリーを一時フォルダに写し、写した先を今のフォルダにして、ruff と jscpd を別のプロセスで走らせるので、medium。
実行(この階層で): python -m unittest tests/medium_test_lint.py
"""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "lint.py"
IGNORED = shutil.ignore_patterns(".git", "__pycache__", ".ruff_cache", "worktrees")

MAGIC_NUMBER = "def is_answer(value):\n    return value == 4242\n"
DUPLICATED = '''def summarize_orders(orders):
    total_price = 0
    shipped_count = 0
    cancelled_names = []
    for order in orders:
        if order["status"] == "shipped":
            shipped_count += 1
            total_price += order["price"] * order["quantity"]
        elif order["status"] == "cancelled":
            cancelled_names.append(order["customer"]["name"])
    return {"total": total_price, "shipped": shipped_count, "cancelled": sorted(cancelled_names)}
'''


class lintのコマンドは新しく足した違反だけで失敗する(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.copy = Path(self.tmp.name) / "repo"
        shutil.copytree(ROOT, self.copy, ignore=self.ignore)

    def tearDown(self):
        self.tmp.cleanup()

    @staticmethod
    def ignore(directory, names):
        ignored = IGNORED(directory, names)
        # .claude/worktrees/ だけを除き、ほかのフォルダの worktrees という名前は写す
        return ignored if Path(directory).name == ".claude" else ignored - {"worktrees"}

    def add(self, name, text):
        path = self.copy / "scripts" / name
        path.write_text(text, encoding="utf-8")

    def lint(self):
        done = subprocess.run([sys.executable, str(SCRIPT)], cwd=self.copy, capture_output=True,
                              encoding="utf-8", errors="replace", check=False, timeout=300)
        return done.returncode, done.stdout + done.stderr

    def test_今のコードのままなら成功する(self):
        code, out = self.lint()
        self.assertEqual(code, 0, out)

    def test_マジックナンバーを新しく足すと失敗する(self):
        self.add("added_magic.py", MAGIC_NUMBER)
        code, out = self.lint()
        self.assertNotEqual(code, 0, out)
        self.assertIn("PLR2004", out)

    def test_重複を新しく足すと失敗する(self):
        self.add("added_orders_a.py", DUPLICATED)
        self.add("added_orders_b.py", DUPLICATED)
        code, out = self.lint()
        self.assertNotEqual(code, 0, out)
        self.assertIn("added_orders_a.py", out)


if __name__ == "__main__":
    unittest.main()
