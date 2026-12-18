"""claude/vscode-team-list/install_team_list.py が、同じ版が入っていれば入れ直さないテスト。

仕様は docs/specs/install_team_list.py.md。(ADR 0200-1)
code は関数の引数で差し替える(偽の code)ので、ファイルに触らない small。
実行(この階層で): python -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import install_team_list as target

FILES = {"package.json": b"{}", "extension.js": b"a", "team_list.py": b"b", "resources/team.svg": b"c"}


class 偽のcode:
    """呼ばれた引数を記録し、入っている拡張機能の一覧を答える。"""

    def __init__(self, listing):
        self.listing, self.calls = listing, []

    def __call__(self, args):
        self.calls.append(args)
        return 0, self.listing if args[0] == "--list-extensions" else "", ""


class 入れ直すか(unittest.TestCase):
    def test_同じ版が入っていれば_install_extensionを呼ばない(self):
        version = target.content_version(FILES)
        code = 偽のcode(f"other.ext@1.0.0\n{target.EXTENSION_ID}@{version}\n")
        self.assertEqual(target.install(FILES, code, Path("unused")), "チームの一覧の拡張機能は入っています")
        self.assertEqual(code.calls, [["--list-extensions", "--show-versions"]])

    def test_版の字の大小は区別しない(self):
        version = target.content_version(FILES)
        code = 偽のcode(f"{target.EXTENSION_ID.upper()}@{version}\n")
        target.install(FILES, code, Path("unused"))
        self.assertEqual(len(code.calls), 1)

    def test_別の版が入っているだけなら入れる(self):
        self.assertFalse(target.is_installed(f"{target.EXTENSION_ID}@1.0.1\n", target.content_version(FILES)))

    def test_中身が違えば版が変わる(self):
        self.assertNotEqual(target.content_version(FILES),
                            target.content_version({**FILES, "extension.js": b"changed"}))

    def test_版は_1_0_と_SHA_256の先頭8桁の整数(self):
        self.assertRegex(target.content_version(FILES), r"^1\.0\.\d{1,10}$")


if __name__ == "__main__":
    unittest.main()
