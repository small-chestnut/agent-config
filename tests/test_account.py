"""claude/vscode-team-list/account.py の、ファイルに触らない部分(label)のテスト。

仕様は docs/specs/team_list.py.md。(ADR 0204-1)
実行(この階層で): python -m unittest tests/test_account.py
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import account as target


def account(email="me@example.com", org_name="会社", plan="Max", uuid="u1", org="o1"):
    return target.Account(uuid=uuid, org=org, email=email, org_name=org_name, plan=plan)


class label(unittest.TestCase):
    def test_メールアドレスと組織とプランを出す(self):
        self.assertEqual(target.label(account()), "me@example.com · 会社（Max）")

    def test_個人の組織の既定の名前は省く(self):
        got = target.label(account(org_name="me@example.com's Organization", plan="Ultra"))
        self.assertEqual(got, "me@example.com（Ultra）")

    def test_組織もプランも空なら_メールアドレスだけ(self):
        self.assertEqual(target.label(account(org_name="", plan="")), "me@example.com")

    def test_プランだけ空なら括弧を省く(self):
        self.assertEqual(target.label(account(plan="")), "me@example.com · 会社")

    def test_アカウントを読めなければ_読めませんと出す(self):
        self.assertEqual(target.label(None), "アカウントを読めません")

    def test_同じメールアドレスでも組織が違えば_表示が違う(self):
        a = target.label(account(org_name="会社A", plan="Team"))
        b = target.label(account(org_name="会社B", plan="Team", org="o2"))
        self.assertNotEqual(a, b)


if __name__ == "__main__":
    unittest.main()
