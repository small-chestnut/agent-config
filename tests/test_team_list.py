"""claude/vscode-team-list/team_list.py が、claude agents --json の行から、描くツリーを作るテスト。

仕様は docs/specs/team_list.py.md。(ADR 0200-2)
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

ALPHA = "C:\\work\\alpha"
BETA = "C:\\work\\beta"
GAMMA = "C:\\work\\gamma"


def worktree(repo, name="wt-1", sep="\\"):
    return sep.join([repo, ".claude", "worktrees", name])


def raw(name, session_id, cwd=ALPHA, kind="interactive", status="idle"):
    return {"pid": 1, "cwd": cwd, "kind": kind, "sessionId": session_id, "name": name, "status": status}


def no_ticket(task, base):
    return "", ""


def tree(raws, folder="", read_ticket=no_ticket):
    return team_list.build_tree(raws, folder, read_ticket)["nodes"]


def outline(nodes, depth=0):
    """ノードを、(深さ, ラベル, expand) の並びにする。"""
    flat = []
    for n in nodes:
        flat.append((depth, n["label"], n["expand"]))
        flat.extend(outline(n["children"], depth + 1))
    return flat


def walk(nodes):
    for n in nodes:
        yield n
        yield from walk(n["children"])


def find(nodes, label):
    for n in nodes:
        if n["label"] == label:
            return n
        found = find(n["children"], label)
        if found:
            return found
    return None


class リポジトリとタスクごとのまとめ方(unittest.TestCase):
    def test_名前でPL_SE_PG_QA_ほかの会話に分け_リポジトリとタスクの組ごとにまとめる(self):
        nodes = tree([
            raw("0200-b PG", "b-pg"), raw("0100-a SE", "a-se"), raw("alpha PL｜0200", "pl"),
            raw("0200-b SE", "b-se"), raw("0100-a QA", "a-qa"), raw("0100-a PG", "a-pg"),
            raw("雑談", "chat"), raw("0100-a SE", "beta-se", cwd=BETA), raw("beta PL", "beta-pl", cwd=BETA),
        ])
        self.assertEqual(outline(nodes), [
            (0, "alpha PL｜0200", "collapsed"),
            (1, "0100-a SE", "collapsed"), (2, "0100-a QA", "none"), (2, "0100-a PG", "none"),
            (1, "0200-b SE", "collapsed"), (2, "0200-b PG", "none"),
            (1, "ほかの会話(1)", "collapsed"), (2, "雑談", "none"),
            (0, "beta PL", "collapsed"), (1, "0100-a SE", "none"),
        ])

    def test_worktreeのcwdの行は_バックスラッシュでもスラッシュでも_本体のリポジトリにまとめる(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "se1", cwd=worktree(ALPHA)),
                      raw("u SE", "se2", cwd=worktree(ALPHA.replace("\\", "/"), "wt-2", "/"))])
        self.assertEqual(outline(nodes), [(0, "alpha PL", "collapsed"), (1, "t SE", "none"), (1, "u SE", "none")])

    @unittest.skipUnless(os.name == "nt", "大文字と小文字を区別しないのは Windows だけ")
    def test_Windowsでは_大文字と小文字を区別せずに同じリポジトリとみなす(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "se", cwd=worktree(ALPHA.upper()))])
        self.assertEqual(outline(nodes), [(0, "alpha PL", "collapsed"), (1, "t SE", "none")])

    def test_cwdかsessionIdが無い行は捨てる(self):
        broken = [{"name": "t SE", "sessionId": "x"}, {"name": "t PG", "cwd": ALPHA}, "文字列"]
        self.assertEqual(tree(broken), [])

    def test_同じタスクのSEの行が2つなら_最初の1つがSEで_ほかはPG_QAと同じ扱い(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "first"), raw("t SE", "second")])
        self.assertEqual(outline(nodes), [(0, "alpha PL", "collapsed"), (1, "t SE", "collapsed"), (2, "t SE", "none")])
        self.assertEqual(nodes[0]["children"][0]["sessionId"], "first")


class 並びの分かれ道(unittest.TestCase):
    def test_PLが1つのリポジトリはPLの行_0か2つ以上はリポジトリの名前の見出し(self):
        nodes = tree([raw("t SE", "a-se"), raw("alpha PL", "p1", cwd=BETA), raw("beta PL 2", "p2", cwd=BETA),
                      raw("u SE", "b-se", cwd=BETA), raw("g PL", "g-pl", cwd=GAMMA)])
        self.assertEqual(outline(nodes), [
            (0, "alpha", "collapsed"), (1, "t SE", "none"),
            (0, "beta", "collapsed"), (1, "alpha PL", "none"), (1, "beta PL 2", "none"), (1, "u SE", "none"),
            (0, "g PL", "none"),
        ])
        self.assertIsNone(nodes[0]["sessionId"])
        self.assertEqual(nodes[2]["sessionId"], "g-pl")

    def test_SEの無いタスクは_タスク名の見出し(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t PG", "pg"), raw("t QA", "qa")])
        self.assertEqual(outline(nodes), [(0, "alpha PL", "collapsed"), (1, "t", "collapsed"),
                                          (2, "t PG", "none"), (2, "t QA", "none")])
        self.assertIsNone(nodes[0]["children"][0]["sessionId"])

    def test_引数のフォルダのリポジトリが先で開いていて_ほかは名前の順で畳む(self):
        raws = [raw("a PL", "a", cwd=ALPHA), raw("b PL", "b", cwd=BETA), raw("g PL", "g", cwd=GAMMA),
                raw("t SE", "g-se", cwd=GAMMA)]
        nodes = tree(raws, folder=worktree(GAMMA))
        self.assertEqual([(n["label"], n["expand"]) for n in nodes],
                         [("g PL", "expanded"), ("a PL", "none"), ("b PL", "none")])
        nodes = tree(raws, folder="")
        self.assertEqual([n["label"] for n in nodes], ["a PL", "b PL", "g PL"])
        self.assertEqual(nodes[2]["expand"], "collapsed")

    def test_PLもチームの一員も無いリポジトリの行は_一番下の1つのほかの会話にまとめる(self):
        nodes = tree([raw("alpha PL", "pl"), raw("x", "g1", cwd=GAMMA), raw("y", "b1", cwd=BETA),
                      raw("z", "g2", cwd=GAMMA)])
        self.assertEqual(outline(nodes), [(0, "alpha PL", "none"), (0, "ほかの会話(3)", "collapsed"),
                                          (1, "y", "none"), (1, "x", "none"), (1, "z", "none")])

    def test_PG_QAの無いSEは子なし_あれば畳む(self):
        nodes = tree([raw("alpha PL", "pl"), raw("a SE", "a-se"), raw("b SE", "b-se"), raw("b PG", "b-pg")])
        self.assertEqual([(n["label"], n["expand"]) for n in nodes[0]["children"]],
                         [("a SE", "none"), ("b SE", "collapsed")])

    def test_名前の無い行のラベルはsessionIdの先頭8文字(self):
        nodes = tree([raw(None, "0123456789abcdef", cwd=GAMMA)])
        self.assertEqual(nodes[0]["children"][0]["label"], "01234567")


class 説明とツールチップとid(unittest.TestCase):
    def tickets(self, table):
        return lambda task, base: table.get((task, base), ("", ""))

    def test_PLの行の説明は状態に_利用者待ちのタスクの数を足す(self):
        read = self.tickets({("a", worktree(ALPHA)): ("実装中", "返事"), ("b", ALPHA): ("設計中", "返事2"),
                             ("c", ALPHA): ("実装中", "")})
        nodes = tree([raw("alpha PL", "pl", status="busy"), raw("a SE", "a-se", cwd=worktree(ALPHA)),
                      raw("b PG", "b-pg"), raw("c PG", "c-pg"), raw("x PL", "pl2", cwd=BETA, status="starting")],
                     read_ticket=read)
        self.assertEqual(nodes[0]["description"], "動作中 · 利用者待ち 2")
        self.assertEqual(nodes[1]["description"], "starting")

    def test_PLの状態はidleが待機中_stateでも読む(self):
        row = {"cwd": ALPHA, "sessionId": "p", "name": "alpha PL", "kind": "interactive", "state": "idle"}
        self.assertEqual(tree([row])[0]["description"], "待機中")

    def test_SEの行の説明は_利用者待ちがあれば利用者待ち_無ければステータス(self):
        read = self.tickets({("a", ALPHA): ("実装中", "画面の確かめ"), ("b", ALPHA): ("設計中", "")})
        children = tree([raw("alpha PL", "pl"), raw("a SE", "a-se"), raw("b SE", "b-se")],
                        read_ticket=read)[0]["children"]
        self.assertEqual([(c["description"], c["tooltip"]) for c in children],
                         [("利用者待ち", "a SE\n利用者待ち: 画面の確かめ"), ("設計中", "b SE")])

    def test_SEが無いタスクのチケットは_リポジトリのパスの下で読む(self):
        calls = []
        tree([raw("t PG", "pg", cwd=worktree(ALPHA))], read_ticket=lambda task, base: calls.append((task, base)) or ("", ""))
        self.assertEqual(calls, [("t", ALPHA)])

    def test_バックグラウンドの行のツールチップに注意を足す(self):
        nodes = tree([raw("alpha PL", "pl", kind="background")])
        self.assertEqual(nodes[0]["tooltip"], "alpha PL\n" + team_list.BACKGROUND_TIP)

    def test_PG_QAと見出しの説明は空で_見出しのツールチップも空(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t PG", "pg")])
        heading = nodes[0]["children"][0]
        self.assertEqual((heading["description"], heading["tooltip"]), ("", ""))
        self.assertEqual(heading["children"][0]["description"], "")

    def test_idは_作り直しても変わらず_行はsessionId_見出しはリポジトリとタスクから作る(self):
        raws = [raw("alpha PL", "pl"), raw("t PG", "pg"), raw("x", "chat"), raw("g", "g1", cwd=GAMMA)]
        first, second = tree(raws), tree(list(reversed(raws)))
        ids = [sorted(n["id"] for n in walk(nodes)) for nodes in (first, second)]
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(len(set(ids[0])), len(ids[0]))
        self.assertIn("pl", ids[0])
        self.assertTrue(find(first, "t")["id"].startswith("task:"))


class 追うチームのフォルダ(unittest.TestCase):
    def test_SEの行はSEのcwd_SEの無いタスクの見出しは最初のPG_QAのcwd_ほかのノードはnull(self):
        wt_se, wt_pg, wt_qa = worktree(ALPHA, "se"), worktree(ALPHA, "pg"), worktree(ALPHA, "qa")
        nodes = tree([raw("alpha PL", "pl"), raw("a SE", "a-se", cwd=wt_se), raw("a PG", "a-pg", cwd=wt_pg),
                      raw("b QA", "b-qa", cwd=wt_qa), raw("b PG", "b-pg", cwd=wt_pg), raw("雑談", "chat")])
        self.assertIsNone(nodes[0]["follow"])
        se_row, heading, others = nodes[0]["children"]
        self.assertEqual(se_row["follow"], wt_se)
        self.assertEqual(heading["follow"], wt_qa)
        self.assertEqual({n["label"]: n["follow"] for n in se_row["children"] + heading["children"] + others["children"]},
                         {"a PG": None, "b QA": None, "b PG": None, "雑談": None})

    def test_チームのフォルダがworktreeでなければnull_バックスラッシュでもスラッシュでも(self):
        for repo in (ALPHA, ALPHA.replace("\\", "/")):
            with self.subTest(repo=repo):
                nodes = tree([raw("alpha PL", "pl", cwd=repo), raw("a SE", "a-se", cwd=repo),
                              raw("b PG", "b-pg", cwd=repo)])
                self.assertEqual([c["follow"] for c in nodes[0]["children"]], [None, None])

    def test_worktreeのフォルダは_スラッシュ区切りのままでも返す(self):
        cwd = worktree(ALPHA.replace("\\", "/"), "wt-9", "/")
        nodes = tree([raw("alpha PL", "pl"), raw("a SE", "a-se", cwd=cwd)])
        self.assertEqual(nodes[0]["children"][0]["follow"], cwd)


class 同じsessionIdの行(unittest.TestCase):
    def test_interactiveの行を残す(self):
        for kinds in (("background", "interactive"), ("interactive", "background")):
            with self.subTest(kinds=kinds):
                nodes = tree([raw("alpha PL", "same", kind=kinds[0]), raw("alpha PL", "same", kind=kinds[1])])
                self.assertEqual(len(nodes), 1)
                self.assertNotIn("バックグラウンド", nodes[0]["tooltip"])


class claudeが失敗したとき(unittest.TestCase):
    def run_main(self, run, argv=("team_list.py", ALPHA)):
        code, out, _ = helpers.run_main(lambda: team_list.main(list(argv), run=run), b"")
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


class 引数(unittest.TestCase):
    def test_引数のフォルダが無くても動き_nodesを出す(self):
        code, out, _ = helpers.run_main(lambda: team_list.main(["team_list.py"], run=lambda a: (0, "[]", "")), b"")
        self.assertEqual((code, json.loads(out)), (0, {"nodes": []}))

    def test_引数が多ければ使い方を標準エラーに出して終了コード2(self):
        code, out, err = helpers.run_main(lambda: team_list.main(["team_list.py", "a", "b"]), b"")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("使い方", err)


if __name__ == "__main__":
    unittest.main()
