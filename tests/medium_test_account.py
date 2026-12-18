"""claude/vscode-team-list/account.py が、`.claude.json` と会話の記録のファイルから、アカウントを読むテスト。

仕様は docs/specs/team_list.py.md。(ADR 0204-1)
一時フォルダのファイルを読むので medium。
実行(この階層で): python -m unittest tests/medium_test_account.py
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import account as target

OAUTH = {"accountUuid": "u1", "organizationUuid": "o1", "emailAddress": "me@example.com",
         "organizationName": "会社", "planDisplayName": "Max"}


class 作業用のフォルダ(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)


class read_account(作業用のフォルダ):
    def write(self, oauth, folder=None):
        folder = folder or self.root
        folder.mkdir(parents=True, exist_ok=True)
        (folder / ".claude.json").write_text(json.dumps({"oauthAccount": oauth}), encoding="utf-8")

    def test_oauthAccountからアカウントを読む(self):
        self.write(OAUTH)
        self.assertEqual(target.read_account(str(self.root)),
                         target.Account(uuid="u1", org="o1", email="me@example.com", org_name="会社", plan="Max"))

    def test_組織の名前とプランが無ければ空(self):
        self.write({k: v for k, v in OAUTH.items() if k in ("accountUuid", "organizationUuid", "emailAddress")})
        got = target.read_account(str(self.root))
        self.assertEqual((got.org_name, got.plan), ("", ""))

    def test_必須の値が欠けるか空か文字列でなければ_None(self):
        for key in ("accountUuid", "organizationUuid", "emailAddress"):
            for bad in (None, "", 5):
                with self.subTest(key=key, bad=bad):
                    self.write({**OAUTH, key: bad})
                    self.assertIsNone(target.read_account(str(self.root)))
            with self.subTest(key=key, bad="無い"):
                self.write({k: v for k, v in OAUTH.items() if k != key})
                self.assertIsNone(target.read_account(str(self.root)))

    def test_ファイルが無い_JSONでない_形が違えば_None(self):
        self.assertIsNone(target.read_account(str(self.root)))
        (self.root / ".claude.json").write_text("{", encoding="utf-8")
        self.assertIsNone(target.read_account(str(self.root)))
        (self.root / ".claude.json").write_text("[]", encoding="utf-8")
        self.assertIsNone(target.read_account(str(self.root)))
        self.write("文字列")
        self.assertIsNone(target.read_account(str(self.root)))

    def test_引数を省くと_CLAUDE_CONFIG_DIRの下_無ければホームの下を読む(self):
        self.write(OAUTH, self.root / "config")
        self.write({**OAUTH, "accountUuid": "home"}, self.root / "home")
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.root / "config")}):
            self.assertEqual(target.read_account().uuid, "u1")
        env = {k: v for k, v in os.environ.items() if k != "CLAUDE_CONFIG_DIR"}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch("pathlib.Path.home", return_value=self.root / "home"):
            self.assertEqual(target.read_account().uuid, "home")


class read_owner(作業用のフォルダ):
    def write(self, lines, project="p1", session="s1"):
        folder = self.root / project
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{session}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")

    @staticmethod
    def owner(account, org):
        return json.dumps({"type": "session-owner", "accountUuid": account, "organizationUuid": org, "sessionId": "s1"})

    def test_最後のsession_ownerの行のアカウントを返す(self):
        self.write([self.owner("a1", "o1"), json.dumps({"type": "user", "message": "x"}), self.owner("a2", "o2")])
        self.assertEqual(target.read_owner("s1", self.root), ("a2", "o2"))

    def test_session_ownerを含まない行は_JSONとして読まない(self):
        self.write(["これは JSON でない行", self.owner("a1", "o1"), "{壊れた"])
        self.assertEqual(target.read_owner("s1", self.root), ("a1", "o1"))

    def test_session_ownerの行が無い_ファイルが無い_値が文字列でなければ_None(self):
        self.write([json.dumps({"type": "user"})])
        self.assertIsNone(target.read_owner("s1", self.root))
        self.assertIsNone(target.read_owner("none", self.root))
        self.write([self.owner("a1", None)], session="s2")
        self.assertIsNone(target.read_owner("s2", self.root))

    def test_記号を含むsessionIdは読まない(self):
        self.write([self.owner("a1", "o1")], session="s1")
        self.assertIsNone(target.read_owner("*", self.root))
        self.assertIsNone(target.read_owner("../p1/s1", self.root))


if __name__ == "__main__":
    unittest.main()
