"""claude/vscode-team-list/desktop_sessions.py が、デスクトップアプリの保存ファイルを読むテスト。

仕様は docs/specs/team_list.py.md。(ADR 0203-1)
一時フォルダに保存ファイルを書いて読むので medium。
実行(この階層で): python -m unittest tests/medium_test_desktop_sessions.py
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import account as account_module
import desktop_sessions as target


class PowerShellの出力(unittest.TestCase):
    @unittest.skipUnless(os.name == "nt" and shutil.which("powershell"), "Windows PowerShell が要る")
    def test_日本語のパスが化けずに読める(self):
        command = ["powershell", "-NoProfile", "-Command", target.UTF8_OUTPUT + "'C:\\ユーザー\\テスト'"]
        self.assertEqual(target.run_command(command).strip(), "C:\\ユーザー\\テスト")

    def test_Windowsのコマンドは_出力を_UTF8に変えてから出す(self):
        self.assertTrue(target.WINDOWS_COMMAND[-1].startswith(target.UTF8_OUTPUT))


class 保存ファイル(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def store(self, account="acc", org="org"):
        path = self.root / "claude-code-sessions" / account / org
        path.mkdir(parents=True, exist_ok=True)
        return path

    def write(self, store, id_, **fields):
        data = {"sessionId": id_, "cwd": "C:\\r", "title": id_, "cliSessionId": f"cli-{id_}", "lastActivityAt": 1, **fields}
        (store / f"{id_}.json").write_text(json.dumps(data), encoding="utf-8")

    def ids(self, stores):
        return [sorted(r.id for r in store.records) for store in stores]

    def test_archived_sessions_idxにある会話とisArchivedの会話を読まない(self):
        store = self.store()
        self.write(store, "local_live")
        self.write(store, "local_flag", isArchived=True)
        self.write(store, "local_idx")
        (store / "local_idx.json").write_text("これは読まれない JSON でない中身", encoding="utf-8")
        (store / "archived-sessions.idx").write_text(json.dumps({"v": 1, "archived": ["local_idx"]}), encoding="utf-8")
        self.assertEqual(self.ids(target.read_stores([str(self.root)])), [["local_live"]])

    def test_フォルダごとに1つの並びを返し_フォルダのアカウントと組織を添える(self):
        self.write(self.store("a1", "o1"), "local_1")
        self.write(self.store("a2", "o2"), "local_2")
        stores = target.read_stores([str(self.root)])
        self.assertEqual(sorted(self.ids(stores)), [["local_1"], ["local_2"]])
        self.assertEqual(sorted((s.account, s.org) for s in stores), [("a1", "o1"), ("a2", "o2")])

    def test_壊れたファイルは飛ばし_idxが無くても読める(self):
        store = self.store()
        self.write(store, "local_ok")
        (store / "local_bad.json").write_text("{", encoding="utf-8")
        (store / "local_list.json").write_text("[]", encoding="utf-8")
        (store / "archived-sessions.idx").write_text("{", encoding="utf-8")
        self.assertEqual(self.ids(target.read_stores([str(self.root)])), [["local_ok"]])

    def test_config_jsonのアカウントと組織が両方同じフォルダだけがsigned_in(self):
        for account, org in (("a1", "o1"), ("a1", "o2"), ("a2", "o1")):
            self.store(account, org)

        def signed_in():
            return [(s.account, s.org) for s in target.read_stores([str(self.root)]) if s.signed_in]

        self.assertEqual(signed_in(), [])
        config = self.root / "config.json"
        config.write_text(json.dumps({"lastKnownAccountUuid": "a1", "lastActiveOrgUuid": "o1"}), encoding="utf-8")
        self.assertEqual(signed_in(), [("a1", "o1")])
        for broken in ("{", "[]", json.dumps({"lastKnownAccountUuid": "a1"}),
                       json.dumps({"lastKnownAccountUuid": "a1", "lastActiveOrgUuid": 1})):
            with self.subTest(config=broken):
                config.write_text(broken, encoding="utf-8")
                self.assertEqual(signed_in(), [])

    def test_動いている会話のidが_アーカイブした会話のcliSessionIdか消す前のidにあればarchivedに入る(self):
        store = self.store()
        self.write(store, "local_live", cliSessionId="live", priorCliSessionIds=["live-left"])
        self.write(store, "local_flag", cliSessionId="flag", isArchived=True)
        self.write(store, "local_idx", cliSessionId="idx", priorCliSessionLeftAt={"idx-left": 1}, title="only-text")
        self.write(store, "local_none", cliSessionId=None, priorCliSessionIds=["none-left"])
        (store / "local_bad.json").write_text("{ idx", encoding="utf-8")
        archived = {"v": 1, "archived": ["local_idx", "local_none", "local_bad", "local_missing"]}
        (store / "archived-sessions.idx").write_text(json.dumps(archived), encoding="utf-8")
        live_ids = {"live", "live-left", "flag", "idx", "idx-left", "none-left", "only-text", "unknown"}
        (got,) = target.read_stores([str(self.root)], live_ids)
        self.assertEqual([r.id for r in got.records], ["local_live"])
        self.assertEqual(got.archived, {"flag", "idx", "idx-left", "none-left"})

    def test_無いフォルダでも例外を出さない(self):
        self.assertEqual(target.read_stores([str(self.root / "none")]), [])
        self.assertEqual(target.read_stores([]), [])

    def test_read_desktopは例外が出ても空を返す(self):
        self.assertEqual(target.read_desktop({"x"}, None, roots=lambda: {}["x"]), target.Desktop([], set()))
        me = account_module.Account(uuid="a1", org="o1", email="e", org_name="", plan="")
        self.assertEqual(target.read_desktop({"x"}, me, roots=lambda: {}["x"]), target.Desktop([], set()))

    def test_read_desktopは動いている会話のあるフォルダの会話を返す_アカウントがNoneなら全部のフォルダから(self):
        self.write(self.store("a1", "o1"), "local_1", cliSessionId="cli-live")
        self.write(self.store("a2", "o2"), "local_2", lastActivityAt=9_999)
        got = target.read_desktop({"cli-live"}, None, roots=lambda: [str(self.root)])
        self.assertEqual(([r.id for r in got.records], got.others), (["local_1"], set()))

    def test_read_desktopは今のアカウントのフォルダの会話をrecordsに_ほかのアカウントの会話をothersにする(self):
        self.write(self.store("a1", "o1"), "local_1", cliSessionId="cli-1")
        self.write(self.store("a2", "o2"), "local_2", cliSessionId="cli-2", lastActivityAt=9_999)
        me = account_module.Account(uuid="a1", org="o1", email="e", org_name="", plan="")
        got = target.read_desktop(set(), me, roots=lambda: [str(self.root)])
        self.assertEqual(([r.id for r in got.records], got.others), (["local_1"], {"cli-2"}))


if __name__ == "__main__":
    unittest.main()
