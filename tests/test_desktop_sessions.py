"""claude/vscode-team-list/desktop_sessions.py の、ファイルにも OS にも触らない部分のテスト。

仕様は docs/specs/team_list.py.md。(ADR 0203-1)
プロセスの読み出しは関数の引数で差し替えるので small。
実行(この階層で): python -m unittest tests/test_desktop_sessions.py
"""
import subprocess
import sys
import unittest
from pathlib import Path
from typing import ClassVar

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import desktop_sessions as target

CMDLINE_ROWS = [
    '"C:\\Program Files\\Claude\\claude.exe" --type=crashpad-handler --user-data-dir=C:\\Users\\Reo\\AppData\\Roaming\\Claude /prefetch:4',
    '"C:\\Program Files\\Claude\\claude.exe" --type=gpu-process --user-data-dir="C:\\Users\\Reo\\AppData\\Roaming\\Claude" --x=1',
    '"C:\\Program Files\\Claude\\claude.exe" --type=renderer --user-data-dir="D:\\My Data\\Claude B" --x=1',
    '"C:\\Program Files\\Claude\\claude.exe" --type=utility',
    '"C:\\Users\\テスト\\Claude.exe" --user-data-dir=C:\\ユーザー\\テスト\\Claude',
    "",
]
CMDLINES = "\n".join(CMDLINE_ROWS)


def record(id_, cli, last, title="t"):
    return target.Record(id=id_, title=title, cwd="C:\\r", cli=cli, last=last)


class desktop_roots(unittest.TestCase):
    def test_コマンドラインから_user_data_dirを集め_引用符を外し_重ねない(self):
        roots = target.desktop_roots(run=lambda args: CMDLINES)
        self.assertEqual(roots, ["C:\\Users\\Reo\\AppData\\Roaming\\Claude", "D:\\My Data\\Claude B",
                                 "C:\\ユーザー\\テスト\\Claude"])

    def test_psの出力は引数を引用符で囲まないので_空白を含む値は次の引数か行の終わりまで(self):
        rows = [
            "/Applications/Claude.app/Contents/MacOS/Claude --user-data-dir=/Users/me/Library/Application Support/Claude --x=1",
            "/Applications/Claude.app/Contents/MacOS/Claude --type=gpu --user-data-dir=/Users/me/Library/Application Support/Claude",
            "/Applications/Claude.app/Contents/MacOS/Claude --user-data-dir=/Users/me/B /prefetch:4",
            "/usr/bin/vim notes.txt",
        ]
        ps = "\n".join(rows)
        self.assertEqual(target.desktop_roots(run=lambda args: ps),
                         ["/Users/me/Library/Application Support/Claude", "/Users/me/B"])

    def test_プロセスを読めなければ空(self):
        def broken(args):
            raise OSError("動かせない")

        def slow(args):
            raise subprocess.TimeoutExpired(args, 30)

        for run in (broken, slow):
            with self.subTest(run=run.__name__):
                self.assertEqual(target.desktop_roots(run=run), [])


class choose(unittest.TestCase):
    def setUp(self):
        self.mine = [record("local_a", "cli-a", 100), record("local_b", None, 50)]
        self.other = [record("local_c", "cli-c", 900)]

    def test_動いている会話を持つフォルダのRecordを全部返し_ほかのフォルダは返さない(self):
        self.assertEqual(target.choose([self.mine, self.other], {"cli-a"}), self.mine)

    def test_動いている会話がどこにも無ければ_lastの最も大きいフォルダだけ(self):
        self.assertEqual(target.choose([self.mine, self.other], {"none"}), self.other)

    def test_Recordが1つも無ければ空(self):
        self.assertEqual(target.choose([[], []], {"x"}), [])
        self.assertEqual(target.choose([], set()), [])


class record_of(unittest.TestCase):
    BASE: ClassVar[dict] = {"cwd": "C:\\r", "title": "名前", "cliSessionId": "cli-1", "lastActivityAt": 5}

    def test_話しかけた会話は_cliSessionIdを持つ(self):
        got = target.record_of("local_x", self.BASE)
        self.assertEqual(got, target.Record(id="local_x", title="名前", cwd="C:\\r", cli="cli-1", last=5))

    def test_cliSessionIdが無ければ_cliはNone(self):
        data = {k: v for k, v in self.BASE.items() if k != "cliSessionId"}
        self.assertIsNone(target.record_of("local_x", data).cli)

    def test_priorCliSessionLeftAtにあれば_cliはNone(self):
        data = {**self.BASE, "priorCliSessionLeftAt": {"cli-1": 3}}
        self.assertIsNone(target.record_of("local_x", data).cli)

    def test_cwdが無ければ捨てる_titleとlastが無ければ空と0(self):
        self.assertIsNone(target.record_of("local_x", {"cliSessionId": "c"}))
        got = target.record_of("local_x", {"cwd": "C:\\r", "cliSessionId": "c"})
        self.assertEqual((got.title, got.last), ("", 0))


if __name__ == "__main__":
    unittest.main()
