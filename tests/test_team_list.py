"""claude/vscode-team-list/team_list.py が、claude agents --json の行をチームの一覧に分けるテスト。

仕様は docs/specs/team_list.py.md。(ADR 0200-1)
claude とチケットは関数の引数で差し替える(偽の claude・偽のチケット読み)ので、ファイルに触らない small。
実行(この階層で): python -m unittest discover -s tests
"""
import json
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import team_list

FOLDER = os.path.join(os.path.abspath(os.sep), "work", "repo")
WORKTREE = os.path.join(FOLDER, ".claude", "worktrees", "wt-1")
OUTSIDE = os.path.join(os.path.abspath(os.sep), "work", "other-repo")


def raw(name, session_id, cwd=FOLDER, kind="interactive", status="idle"):
    return {"pid": 1, "cwd": cwd, "kind": kind, "sessionId": session_id, "name": name, "status": status}


def no_ticket(task, se_cwd):
    return "", ""


def build(raws, read_ticket=no_ticket):
    return team_list.build_teams(raws, FOLDER, read_ticket)


class チームへの分け方(unittest.TestCase):
    def test_名前でpl_SE_PG_QA_othersに分け_タスクごとにまとめて_タスク名の順に並べる(self):
        result = build([
            raw("0200-b PG", "b-pg"), raw("0100-a SE", "a-se"), raw("agent-config PL｜0200", "pl"),
            raw("0200-b SE", "b-se"), raw("0100-a QA", "a-qa"), raw("0100-a PG", "a-pg"),
            raw("雑談", "chat"),
        ])
        self.assertEqual([r["sessionId"] for r in result["pl"]], ["pl"])
        self.assertEqual([r["sessionId"] for r in result["others"]], ["chat"])
        self.assertEqual([t["task"] for t in result["teams"]], ["0100-a", "0200-b"])
        first = result["teams"][0]
        self.assertEqual(first["se"], {"name": "0100-a SE", "role": "SE", "sessionId": "a-se",
                                       "kind": "interactive", "state": "idle"})
        self.assertEqual([(m["role"], m["sessionId"]) for m in first["members"]],
                         [("QA", "a-qa"), ("PG", "a-pg")])

    def test_SEの行が無いタスクはseがnullで_PGとQAだけが残る(self):
        team = build([raw("0100-a PG", "a-pg")])["teams"][0]
        self.assertIsNone(team["se"])
        self.assertEqual([m["sessionId"] for m in team["members"]], ["a-pg"])

    def test_statusが無ければstateを使う(self):
        row = {"cwd": FOLDER, "sessionId": "x", "name": "t SE", "kind": "interactive", "state": "busy"}
        self.assertEqual(build([row])["teams"][0]["se"]["state"], "busy")

    def test_ステータスと利用者待ちは_そのタスクのSEのcwdとともにチケット読みに渡す(self):
        calls = []

        def read(task, se_cwd):
            calls.append((task, se_cwd))
            return "実装中", "許可待ち"

        result = build([raw("t SE", "se", cwd=WORKTREE), raw("u PG", "pg")], read)
        self.assertEqual(calls, [("t", WORKTREE), ("u", None)])
        self.assertEqual((result["teams"][0]["status"], result["teams"][0]["waiting"]), ("実装中", "許可待ち"))


class 対象のフォルダの外の行(unittest.TestCase):
    def test_cwdが引数のフォルダの外の行を捨てる(self):
        result = build([raw("t SE", "in"), raw("u SE", "out", cwd=OUTSIDE),
                        raw("v SE", "sibling", cwd=FOLDER + "-2"), raw("PL", "pl-out", cwd=OUTSIDE)])
        self.assertEqual([t["task"] for t in result["teams"]], ["t"])
        self.assertEqual(result["pl"], [])

    def test_worktreeの下の行は残す(self):
        result = build([raw("t SE", "se", cwd=WORKTREE)])
        self.assertEqual(result["teams"][0]["se"]["sessionId"], "se")

    @unittest.skipUnless(os.name == "nt", "大文字と小文字を区別しないのは Windows だけ")
    def test_Windowsでは大文字と小文字を区別しない(self):
        result = build([raw("t SE", "se", cwd=FOLDER.upper())])
        self.assertEqual(len(result["teams"]), 1)

    def test_cwdかsessionIdが無い行は捨てる(self):
        broken = [{"name": "t SE", "sessionId": "x"}, {"name": "t PG", "cwd": FOLDER}, "文字列"]
        self.assertEqual(build(broken), {"pl": [], "others": [], "teams": []})


class 同じsessionIdの行(unittest.TestCase):
    def test_interactiveの行を残す(self):
        result = build([raw("t SE", "same", kind="background"), raw("t SE", "same", kind="interactive")])
        self.assertEqual(len(result["teams"]), 1)
        self.assertEqual(result["teams"][0]["se"]["kind"], "interactive")
        self.assertEqual(result["teams"][0]["members"], [])

    def test_interactiveが先でも残る(self):
        result = build([raw("t SE", "same", kind="interactive"), raw("t SE", "same", kind="background")])
        self.assertEqual(result["teams"][0]["se"]["kind"], "interactive")


class claudeが失敗したとき(unittest.TestCase):
    def run_main(self, run):
        code, out, _ = helpers.run_main(lambda: team_list.main(["team_list.py", FOLDER], run=run), b"")
        return code, out

    def assert_error_line(self, run):
        code, out = self.run_main(run)
        self.assertEqual(code, 0)
        self.assertEqual(out.count("\n"), 1)
        self.assertEqual(list(json.loads(out)), ["error"])
        self.assertTrue(json.loads(out)["error"])

    def test_終了コードが0でなければerrorを出して終了コード0(self):
        self.assert_error_line(lambda args: (1, "", "boom\nどこか"))

    def test_claudeが無ければerrorを出して終了コード0(self):
        def missing(args):
            raise team_list.AgentsError("claude が見つかりません")
        self.assert_error_line(missing)

    def test_出力がJSONでなければerrorを出す(self):
        self.assert_error_line(lambda args: (0, "これは JSON でない", ""))

    def test_出力が配列でなければerrorを出す(self):
        self.assert_error_line(lambda args: (0, "{}", ""))

    def test_claude_agents_json_を呼ぶ(self):
        calls = []
        team_list.fetch_agents(lambda args: (calls.append(args), (0, "[]", ""))[1])
        self.assertEqual(calls, [["agents", "--json"]])


if __name__ == "__main__":
    unittest.main()
