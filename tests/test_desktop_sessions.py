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
import account as account_module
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


def record(id_, cli, last, title="t", left=()):
    return target.Record(id=id_, title=title, cwd="C:\\r", cli=cli, last=last, left=frozenset(left))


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


def store(account, org, *records, archived=(), signed_in=False):
    return target.Store(account=account, org=org, records=list(records), archived=frozenset(archived), signed_in=signed_in)


class select_stores(unittest.TestCase):
    """今のアカウントのフォルダだけを records にし、ほかのフォルダの会話の cli を others にする。(R1-1・R1-2・R1-3)"""
    ME = account_module.Account(uuid="a1", org="o1", email="me@example.com", org_name="", plan="")

    def setUp(self):
        self.mine = store("a1", "o1", record("local_a", "cli-a", 100), record("local_b", None, 50))
        self.work = store("a2", "o2", record("local_c", "cli-c", 900))
        self.third = store("a3", "o3", record("local_d", "cli-d", 800))
        self.same_account_other_org = store("a1", "o9", record("local_e", "cli-e", 700))

    def test_今のアカウントのフォルダだけをrecordsにし_ほかのフォルダの会話をothersにする(self):
        got = target.select_stores([self.mine, self.work, self.third], self.ME, {"cli-c"})
        self.assertEqual(got, target.Desktop(records=self.mine.records, others={"cli-c", "cli-d"}))

    def test_アカウントが変われば_recordsもothersも変わる(self):
        other_me = account_module.Account(uuid="a3", org="o3", email="x@example.com", org_name="", plan="")
        got = target.select_stores([self.mine, self.work, self.third], other_me, set())
        self.assertEqual(got, target.Desktop(records=self.third.records, others={"cli-a", "cli-c"}))

    def test_同じアカウントでも組織が違えば_ほかのフォルダ(self):
        got = target.select_stores([self.mine, self.same_account_other_org], self.ME, set())
        self.assertEqual((got.records, got.others), (self.mine.records, {"cli-e"}))

    def test_今のアカウントのフォルダの中で_動いている会話のあるフォルダを選ぶ(self):
        second = store("a1", "o1", record("local_f", "cli-f", 10))
        got = target.select_stores([self.mine, second], self.ME, {"cli-f"})
        self.assertEqual(got.records, second.records)

    def test_今のアカウントのフォルダが無ければ_recordsは空でothersに全部(self):
        got = target.select_stores([self.work], self.ME, set())
        self.assertEqual(got, target.Desktop(records=[], others={"cli-c"}))

    def test_アカウントがNoneなら_今までどおり_全部のフォルダから選びothersは空(self):
        got = target.select_stores([self.mine, self.work], None, set())
        self.assertEqual(got, target.Desktop(records=self.work.records, others=set()))
        got = target.select_stores([self.mine, self.work], None, {"cli-a"})
        self.assertEqual(got, target.Desktop(records=self.mine.records, others=set()))

    def test_ログインしているアプリのフォルダがあれば_動いている会話がほかのフォルダにもあっても_そのフォルダだけをrecordsにし_ほかをhiddenにする(self):
        signed_in = store("a1", "o1", record("local_f", "cli-f", 10), signed_in=True)
        stale = store("a1", "o1", record("local_f", "cli-f", 10), record("local_g", "cli-g", 900, left=["cli-g0"]))
        for account in (self.ME, None):
            with self.subTest(account=account):
                got = target.select_stores([stale, signed_in], account, {"cli-f", "cli-g"})
                self.assertEqual(got.records, signed_in.records)
                self.assertEqual(got.hidden, {"cli-g", "cli-g0"} if account else set())

    def test_アーカイブした会話と消す前のidは_今のアカウントならhidden_ほかのアカウントならothersに入り_recordsのcliは入らない(self):
        mine = store("a1", "o1", record("local_a", "cli-a", 1, left=["left-a"]), archived=["old-a", "cli-a"])
        work = store("a2", "o2", record("local_c", "cli-c", 1, left=["left-c"]), archived=["old-c", "cli-a"])
        got = target.select_stores([mine, work], self.ME, set())
        self.assertEqual(got.hidden, {"left-a", "old-a"})
        self.assertEqual(got.others, {"cli-c", "left-c", "old-c"})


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

    def test_消す前のidをleftに集め_cliは入れない_まだ話しかけていなければcliSessionIdも入る(self):
        data = {**self.BASE, "priorCliSessionIds": ["p1", "cli-1", 3, ""], "priorCliSessionLeftAt": {"p2": 3}}
        self.assertEqual(target.record_of("local_x", data).left, {"p1", "p2"})
        data = {**self.BASE, "priorCliSessionIds": "形が違う", "priorCliSessionLeftAt": {"cli-1": 3}}
        got = target.record_of("local_x", data)
        self.assertEqual((got.cli, got.left), (None, {"cli-1"}))

    def test_cwdが無ければ捨てる_titleとlastが無ければ空と0(self):
        self.assertIsNone(target.record_of("local_x", {"cliSessionId": "c"}))
        got = target.record_of("local_x", {"cwd": "C:\\r", "cliSessionId": "c"})
        self.assertEqual((got.title, got.last), ("", 0))


if __name__ == "__main__":
    unittest.main()
