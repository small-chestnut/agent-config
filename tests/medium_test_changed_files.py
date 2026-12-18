"""claude/vscode-team-list/changed_files.py を、一時フォルダの git のリポジトリで動かすテスト。

仕様は docs/specs/changed_files.py.md。(ADR 0201-4)
実際の git とファイルを使うので medium。
実行(この階層で): python -m unittest tests/medium_test_changed_files.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import changed_files

SCRIPT = Path(changed_files.__file__)


class 実際のリポジトリ(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        config = self.root / "gitconfig"
        config.write_text("", encoding="utf-8")
        self.env = dict(os.environ, GIT_CONFIG_GLOBAL=str(config), GIT_CONFIG_NOSYSTEM="1",
                        GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
        self.work = self.root / "work"
        self.work.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write("README.md", "a\nb\nc\n")
        self.write("src/keep.py", "x\n")
        self.write("src/edit.py", "1\n2\n3\n")
        self.commit("first")
        self.main_commit = self.git("rev-parse", "HEAD")

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.work, env=self.env, check=True,
                              capture_output=True, encoding="utf-8").stdout.strip()

    def write(self, rel, text):
        path = self.work / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8", newline="\n")

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)

    def run_script(self, folder=None):
        done = subprocess.run([sys.executable, "-X", "utf8", str(SCRIPT), str(folder or self.work)],
                              check=False, env=self.env, capture_output=True, encoding="utf-8")
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def paths(self, result):
        found = []

        def walk(nodes):
            for n in nodes:
                if "children" in n:
                    walk(n["children"])
                else:
                    found.append((n["path"], n["added"], n["removed"]))
        walk(result["nodes"])
        return found

    def test_mainから切ったブランチで_コミットした変更と作業ツリーの変更と新しいファイルが_始めたときからの増減で出る(self):
        self.git("switch", "-q", "-c", "work-branch")
        self.write("src/edit.py", "1\n2\nthree\nfour\n")
        self.commit("edit")
        self.write("README.md", "a\n")
        self.write("docs/new.md", "l1\nl2\nl3")
        result = self.run_script()
        self.assertEqual(result["base"], self.main_commit)
        self.assertEqual(sorted(self.paths(result)), [
            ("README.md", 0, 2), ("docs/new.md", 3, 0), ("src/edit.py", 2, 1)])
        self.assertEqual((result["added"], result["removed"]), (5, 3))
        self.assertEqual([n["path"] for n in result["nodes"]], ["docs", "src", "README.md"])

    def test_mainの上なら_まだコミットしていない変更だけ(self):
        self.write("src/edit.py", "1\n")
        self.assertEqual(self.paths(self.run_script()), [("src/edit.py", 0, 2)])

    def test_ignoreしたファイルとバイナリは_数えない_バイナリは0(self):
        self.write(".gitignore", "ignored.txt\n")
        self.write("ignored.txt", "x\n")
        (self.work / "pic.bin").write_bytes(b"\x00\x01\x02\n\x00")
        paths = {p: (a, r) for p, a, r in self.paths(self.run_script())}
        self.assertNotIn("ignored.txt", paths)
        self.assertEqual(paths["pic.bin"], (0, 0))
        self.assertEqual(paths[".gitignore"], (1, 0))

    def test_サブフォルダを渡すと_そのフォルダからの相対パスで_その下だけ(self):
        self.write("src/edit.py", "1\n")
        self.write("README.md", "z\n")
        self.write("src/sub/new.py", "n\n")
        result = self.run_script(self.work / "src")
        self.assertEqual(sorted(self.paths(result)), [("edit.py", 0, 2), ("sub/new.py", 1, 0)])

    def test_日本語の名前のファイル(self):
        self.write("仕様/設計 書.md", "あ\nい\n")
        self.assertEqual(self.paths(self.run_script()), [("仕様/設計 書.md", 2, 0)])

    def test_gitのフォルダでなければerror(self):
        outside = self.root / "outside"
        outside.mkdir()
        result = self.run_script(outside)
        self.assertEqual(list(result), ["error"])

    def test_行の数え方(self):
        cases = {"empty": (b"", 0), "no-newline": (b"a\nb", 2), "newline": (b"a\nb\n", 2), "crlf": (b"a\r\nb\r\n", 2),
                 "binary": (b"a\x00b\n", 0), "blank": (b"\n\n", 2)}
        for name, (data, expected) in cases.items():
            with self.subTest(name=name):
                (self.work / name).write_bytes(data)
                self.assertEqual(changed_files.count_file_lines(self.work, name), expected)
        self.assertEqual(changed_files.count_file_lines(self.work, "no-such-file"), 0)


if __name__ == "__main__":
    unittest.main()
