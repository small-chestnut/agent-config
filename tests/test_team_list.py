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
import account as account_module
import desktop_sessions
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


def no_desktop(ids, account):
    return desktop_sessions.Desktop([], set())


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


class リポジトリとまとめ方(unittest.TestCase):
    def test_名前でPL_SE_PG_QA_ほかの会話に分け_SEはピン留め済み_ほかはリポジトリごとにまとめる(self):
        nodes = tree([
            raw("0200-b PG", "b-pg"), raw("0100-a SE", "a-se"), raw("alpha PL｜0200", "pl"),
            raw("0200-b SE", "b-se"), raw("0100-a QA", "a-qa"), raw("0100-a PG", "a-pg"),
            raw("雑談", "chat"), raw("0100-a SE", "beta-se", cwd=BETA), raw("beta PL", "beta-pl", cwd=BETA),
        ])
        self.assertEqual(outline(nodes), [
            (0, "ピン留め済み", "expanded"),
            (1, "0100-a SE", "none"), (1, "0100-a SE", "none"), (1, "0200-b SE", "none"),
            (0, "alpha", "expanded"),
            (1, "alpha PL｜0200", "expanded"),
            (2, "0100-a QA", "none"), (2, "0100-a PG", "none"), (2, "0200-b PG", "none"), (2, "雑談", "none"),
            (0, "beta", "expanded"),
            (1, "beta PL", "none"),
        ])
        self.assertEqual([c["sessionId"] for c in nodes[0]["children"]], ["a-se", "beta-se", "b-se"])

    def test_worktreeのcwdの行は_バックスラッシュでもスラッシュでも_本体のリポジトリにまとめる(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "se1", cwd=worktree(ALPHA)),
                      raw("u SE", "se2", cwd=worktree(ALPHA.replace("\\", "/"), "wt-2", "/"))])
        self.assertEqual(outline(nodes), [(0, "ピン留め済み", "expanded"), (1, "t SE", "none"), (1, "u SE", "none"),
                                          (0, "alpha", "expanded"), (1, "alpha PL", "none")])

    @unittest.skipUnless(os.name == "nt", "大文字と小文字を区別しないのは Windows だけ")
    def test_Windowsでは_大文字と小文字を区別せずに同じリポジトリとみなす(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t PG", "pg", cwd=worktree(ALPHA.upper()))])
        self.assertEqual(outline(nodes), [(0, "alpha", "expanded"), (1, "alpha PL", "expanded"), (2, "t PG", "none")])

    def test_cwdかsessionIdが無い行は捨てる(self):
        broken = [{"name": "t SE", "sessionId": "x"}, {"name": "t PG", "cwd": ALPHA}, "文字列"]
        self.assertEqual(tree(broken), [])

    def test_同じタスクのSEの行が2つなら_最初の1つがSEで_ほかはPG_QAと同じ扱い(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "first"), raw("t SE", "second")])
        self.assertEqual(outline(nodes), [(0, "ピン留め済み", "expanded"), (1, "t SE", "none"),
                                          (0, "alpha", "expanded"), (1, "alpha PL", "expanded"), (2, "t SE", "none")])
        self.assertEqual(nodes[0]["children"][0]["sessionId"], "first")
        self.assertEqual(nodes[1]["children"][0]["children"][0]["sessionId"], "second")


class 並びの分かれ道(unittest.TestCase):
    def test_PLが1つのリポジトリはPLの下に並べ_0か2つ以上はPLと並べて見出しの下に置く(self):
        nodes = tree([raw("alpha PL", "p1", cwd=BETA), raw("beta PL 2", "p2", cwd=BETA), raw("x PG", "b-pg", cwd=BETA),
                      raw("g PL", "g-pl", cwd=GAMMA), raw("g PG", "g-pg", cwd=GAMMA), raw("雑談", "chat", cwd=ALPHA)])
        self.assertEqual(outline(nodes), [
            (0, "alpha", "expanded"), (1, "雑談", "none"),
            (0, "beta", "expanded"), (1, "alpha PL", "none"), (1, "beta PL 2", "none"), (1, "x PG", "none"),
            (0, "gamma", "expanded"), (1, "g PL", "expanded"), (2, "g PG", "none"),
        ])
        self.assertIsNone(nodes[0]["sessionId"])
        self.assertEqual(nodes[1]["children"][0]["sessionId"], "p1")

    def test_SEしか無いリポジトリには_見出しを出さない(self):
        nodes = tree([raw("t SE", "se"), raw("g PL", "g-pl", cwd=GAMMA)])
        self.assertEqual(outline(nodes), [(0, "ピン留め済み", "expanded"), (1, "t SE", "none"),
                                          (0, "gamma", "expanded"), (1, "g PL", "none")])

    def test_SEが1つも無ければ_ピン留め済みの見出しを出さない(self):
        nodes = tree([raw("alpha PL", "pl")])
        self.assertEqual(outline(nodes), [(0, "alpha", "expanded"), (1, "alpha PL", "none")])

    def test_ピン留め済みの下は_全部のリポジトリのSEをタスクの名前の順(self):
        nodes = tree([raw("b SE", "b-se", cwd=GAMMA), raw("a SE", "a-se", cwd=BETA), raw("c SE", "c-se")])
        self.assertEqual([c["sessionId"] for c in nodes[0]["children"]], ["a-se", "b-se", "c-se"])

    def test_リポジトリの見出しは_会話のupdatedAtの最も新しいものが新しい順_引数のフォルダで順は変わらない(self):
        raws = [raw("a PL", "a", cwd=ALPHA), raw("a2 PL", "a2", cwd=ALPHA),
                raw("b PL", "b", cwd=BETA), raw("g PL", "g", cwd=GAMMA)]
        updated = {"a": 100, "a2": 400, "b": 300, "g": 200}.get
        for folder in ("", worktree(GAMMA), worktree(ALPHA)):
            nodes = team_list.build_tree(raws, folder, no_ticket, updated)["nodes"]
            self.assertEqual([n["label"] for n in nodes], ["alpha", "beta", "gamma"])
        updated = {"a": 100, "a2": 150, "b": 300, "g": 200}.get
        nodes = team_list.build_tree(raws, "", no_ticket, updated)["nodes"]
        self.assertEqual([n["label"] for n in nodes], ["beta", "gamma", "alpha"])

    def test_updatedAtの無いリポジトリは後ろで_同じなら名前の順_大文字と小文字は区別しない(self):
        raws = [raw("z PL", "z", cwd="C:\\work\\Zed"), raw("b PL", "b", cwd=BETA),
                raw("a PL", "a", cwd=ALPHA), raw("g PL", "g", cwd=GAMMA)]
        nodes = team_list.build_tree(raws, "", no_ticket, {"g": 5}.get)["nodes"]
        self.assertEqual([n["label"] for n in nodes], ["gamma", "alpha", "beta", "Zed"])
        nodes = team_list.build_tree(raws, "", no_ticket, {"b": 7, "z": 7}.get)["nodes"]
        self.assertEqual([n["label"] for n in nodes], ["beta", "Zed", "alpha", "gamma"])

    def test_PLもチームの一員も無いリポジトリも_自分の見出しの下にほかの会話の行を出す(self):
        nodes = tree([raw("alpha PL", "pl"), raw("x", "g1", cwd=GAMMA), raw("y", "b1", cwd=BETA)])
        self.assertEqual(outline(nodes), [(0, "alpha", "expanded"), (1, "alpha PL", "none"),
                                          (0, "beta", "expanded"), (1, "y", "none"),
                                          (0, "gamma", "expanded"), (1, "x", "none")])

    def test_タスク名の見出しも_ほかの会話の見出しも作らず_PG_QAはタスクの名前の順_ほかの会話はその後(self):
        nodes = tree([raw("alpha PL", "pl"), raw("雑談", "chat"), raw("b PG", "b-pg"), raw("a QA", "a-qa"),
                      raw("b QA", "b-qa")])
        self.assertEqual([c["label"] for c in nodes[0]["children"][0]["children"]], ["a QA", "b PG", "b QA", "雑談"])

    def test_名前の無い行のラベルはsessionIdの先頭8文字(self):
        nodes = tree([raw(None, "0123456789abcdef", cwd=GAMMA)])
        self.assertEqual(nodes[0]["children"][0]["label"], "01234567")


class 説明とツールチップとid(unittest.TestCase):
    def tickets(self, table):
        return lambda task, base: table.get((task, base), ("", ""))

    def test_SEの行の説明は_PLが1つなら_PLの名前の下_ほかは空_ほかの行と見出しの説明は空(self):
        nodes = tree([raw("alpha PL", "pl"), raw("a SE", "a-se"), raw("a PG", "a-pg"), raw("b SE", "b-se", cwd=BETA),
                      raw("b2 PL", "p1", cwd=BETA), raw("b3 PL", "p2", cwd=BETA)])
        pinned = nodes[0]["children"]
        self.assertEqual([(c["label"], c["description"]) for c in pinned], [("a SE", "alpha PL の下"), ("b SE", "")])
        self.assertEqual(nodes[0]["description"], "")
        for n in walk(nodes[1:]):
            self.assertEqual(n["description"], "")

    def test_SEの行のツールチップは_名前に_利用者待ちがあればその文を足す(self):
        read = self.tickets({("a", ALPHA): ("実装中", "画面の確かめ"), ("b", ALPHA): ("設計中", "")})
        pinned = tree([raw("alpha PL", "pl"), raw("a SE", "a-se"), raw("b SE", "b-se")], read_ticket=read)[0]["children"]
        self.assertEqual([c["tooltip"] for c in pinned], ["a SE\n利用者待ち: 画面の確かめ", "b SE"])

    def test_SEが無いタスクのチケットは_リポジトリのパスの下で読む(self):
        calls = []
        tree([raw("t PG", "pg", cwd=worktree(ALPHA))], read_ticket=lambda task, base: calls.append((task, base)) or ("", ""))
        self.assertEqual(calls, [("t", ALPHA)])

    def test_バックグラウンドの行のツールチップに注意を足す(self):
        nodes = tree([raw("alpha PL", "pl", kind="background")])
        self.assertEqual(nodes[0]["children"][0]["tooltip"], "alpha PL\n" + team_list.BACKGROUND_TIP)

    def test_見出しのツールチップは空(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "se")])
        self.assertEqual([n["tooltip"] for n in nodes], ["", ""])

    def test_idは_作り直しても変わらず_行はsessionId_見出しはリポジトリから作る(self):
        raws = [raw("alpha PL", "pl"), raw("t PG", "pg"), raw("t SE", "se"), raw("x", "chat"), raw("g", "g1", cwd=GAMMA)]
        first, second = tree(raws), tree(list(reversed(raws)))
        ids = [sorted(n["id"] for n in walk(nodes)) for nodes in (first, second)]
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(len(set(ids[0])), len(ids[0]))
        self.assertIn("pl", ids[0])
        self.assertTrue(find(first, "alpha")["id"].startswith("repo:"))


class 点の印(unittest.TestCase):
    def dots(self, raws, read_ticket=no_ticket):
        return {n["label"]: n["dot"] for n in walk(tree(raws, read_ticket=read_ticket))}

    def test_動いているは灰_待っているはidle_ほかはnull(self):
        dots = self.dots([raw("a PL", "a", status="busy"), raw("b PL", "b", cwd=BETA, status="idle"),
                          raw("c PL", "c", cwd=GAMMA, status="starting")])
        self.assertEqual((dots["a PL"], dots["b PL"], dots["c PL"]), ("gray", "idle", None))

    def test_stateでも読む(self):
        row = {"cwd": ALPHA, "sessionId": "p", "name": "alpha PL", "kind": "interactive", "state": "busy"}
        self.assertEqual(tree([row])[0]["children"][0]["dot"], "gray")

    def test_PLの名前に利用者待ちがあれば_状態にかかわらず橙(self):
        dots = self.dots([raw("alpha PL｜0200 利用者待ち", "a", status="busy"),
                          raw("beta PL｜利用者待ち", "b", cwd=BETA, status="idle")])
        self.assertEqual({dots[k] for k in dots if "PL" in k}, {"orange"})

    def test_チームのチケットに利用者待ちがあれば_SEだけが橙_PG_QAとほかの行は状態のまま(self):
        read = lambda task, base: ("実装中", "返事") if task == "a" else ("実装中", "")
        dots = self.dots([raw("alpha PL", "pl", status="busy"), raw("a SE", "a-se", status="busy"),
                          raw("a PG", "a-pg", status="idle"), raw("a QA", "a-qa", status="busy"),
                          raw("b SE", "b-se", status="idle"), raw("b PG", "b-pg", status="busy"),
                          raw("雑談", "chat", status="busy")], read_ticket=read)
        self.assertEqual(dots["a SE"], "orange")
        self.assertEqual((dots["a PG"], dots["a QA"]), ("idle", "gray"))
        self.assertEqual((dots["alpha PL"], dots["b SE"], dots["b PG"], dots["雑談"]), ("gray", "idle", "gray", "gray"))

    def test_見出しの点は無い(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "se")])
        self.assertEqual([n["dot"] for n in nodes], [None, None])

    def test_updatedAtは_会話の行だけが持ち_引数の関数で引く(self):
        nodes = team_list.build_tree([raw("alpha PL", "pl"), raw("t SE", "se")], "", no_ticket,
                                     lambda session_id: {"pl": 1234}.get(session_id))["nodes"]
        self.assertEqual([n["updatedAt"] for n in nodes], [None, None])
        self.assertEqual(nodes[0]["children"][0]["updatedAt"], None)
        self.assertEqual(nodes[1]["children"][0]["updatedAt"], 1234)


class 行のリポジトリと空の会話(unittest.TestCase):
    def test_会話の行はリポジトリのパスをrepoに持ち_worktreeの行も本体のリポジトリ_見出しはnull(self):
        nodes = tree([raw("alpha PL", "pl"), raw("t SE", "se", cwd=worktree(ALPHA)), raw("t PG", "pg", cwd=worktree(ALPHA, "wt-2")),
                      raw("x", "g", cwd=GAMMA)])
        found = {n["label"]: n["repo"] for n in walk(nodes)}
        self.assertEqual(found, {"ピン留め済み": None, "t SE": ALPHA, "alpha": None, "alpha PL": ALPHA,
                                 "t PG": ALPHA, "gamma": None, "x": GAMMA})

    def test_repoは_スラッシュ区切りの行ならスラッシュ区切り(self):
        repo = ALPHA.replace("\\", "/")
        nodes = tree([raw("alpha PL", "pl", cwd=worktree(repo, "wt", "/"))])
        self.assertEqual(nodes[0]["children"][0]["repo"], repo)

    def updated(self, table):
        return lambda session_id: table.get(session_id)

    def labels(self, raws, table=None):
        nodes = team_list.build_tree(raws, "", no_ticket, self.updated(table or {}))["nodes"]
        return [n["label"] for n in walk(nodes)]

    def test_記録が無く_名前が_cwdの最後のフォルダ名_16進数2桁_の行は出さない(self):
        labels = self.labels([raw("alpha PL", "pl"), raw("alpha-6d", "empty"), raw("wt-1-0f", "e2", cwd=worktree(ALPHA)),
                              raw("alpha-d2", "e3", cwd=GAMMA)], {"pl": 1})
        self.assertNotIn("alpha-6d", labels)
        self.assertNotIn("wt-1-0f", labels)
        self.assertIn("alpha-d2", labels)  # gamma の仮の名前ではない

    def test_記録があれば出す_名前を付けて始めたばかりで記録の無い行も出す(self):
        labels = self.labels([raw("alpha PL", "pl"), raw("alpha-6d", "has-record"), raw("alpha-xyz", "named"),
                              raw("alpha-6", "short"), raw("alpha-6d0", "long")], {"has-record": 5})
        for name in ("alpha-6d", "alpha-xyz", "alpha-6", "alpha-6d0"):
            self.assertIn(name, labels)

    def test_空の会話は_会話のタブの名前の辞書にも入れない(self):
        tabs = team_list.build_tree([raw("alpha-6d", "empty"), raw("x", "y")], "", no_ticket)["tabs"]
        self.assertEqual(tabs, {"x": ALPHA})


class 会話のタブの名前(unittest.TestCase):
    def tabs(self, raws):
        return team_list.build_tree(raws, "", no_ticket)["tabs"]

    def test_全部のリポジトリの全部の会話の行の名前から_cwdを引く_26文字以上は24文字と省略記号(self):
        short, boundary, long_ = "あ" * 5, "x" * 25, "y" * 26
        tabs = self.tabs([raw(short, "1"), raw(boundary, "2", cwd=BETA), raw(long_, "3", cwd=GAMMA, kind="background"),
                          raw("t SE", "4", cwd=worktree(ALPHA)), raw("雑談", "5", cwd=BETA)])
        self.assertEqual(tabs, {short: ALPHA, boundary: BETA, "y" * 24 + "…": GAMMA,
                                "t SE": worktree(ALPHA), "雑談": BETA})

    def test_同じタブの名前に違うcwdの行が2つ以上なら_null_同じcwdならそのcwd(self):
        tabs = self.tabs([raw("t SE", "1", cwd=worktree(ALPHA)), raw("t SE", "2", cwd=worktree(BETA)),
                          raw("t SE", "3", cwd=worktree(ALPHA)), raw("u PG", "4"), raw("u PG", "5")])
        self.assertEqual(tabs, {"t SE": None, "u PG": ALPHA})

    def test_名前の無い行は入れない(self):
        self.assertEqual(self.tabs([raw(None, "1"), raw("", "2"), raw("x", "3")]), {"x": ALPHA})

    def test_同じsessionIdの行は1つとして数える(self):
        tabs = self.tabs([raw("t SE", "same", cwd=worktree(ALPHA), kind="background"),
                          raw("t SE", "same", cwd=worktree(BETA))])
        self.assertEqual(tabs, {"t SE": worktree(BETA)})


class 同じsessionIdの行(unittest.TestCase):
    def test_interactiveの行を残す(self):
        for kinds in (("background", "interactive"), ("interactive", "background")):
            with self.subTest(kinds=kinds):
                nodes = tree([raw("alpha PL", "same", kind=kinds[0]), raw("alpha PL", "same", kind=kinds[1])])
                self.assertEqual(len(nodes), 1)
                self.assertNotIn("バックグラウンド", nodes[0]["tooltip"])


class claudeが失敗したとき(unittest.TestCase):
    def run_main(self, run, argv=("team_list.py", ALPHA)):
        code, out, _ = helpers.run_main(lambda: team_list.main(list(argv), run=run, desktop=no_desktop, get_account=lambda: None), b"")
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


class プロセスの止まった会話(unittest.TestCase):
    """デスクトップアプリの保存ファイルの会話(プロセスが止まっていて claude agents に無い)を足す。(ADR 0203-1)"""

    def stored(self, id_, title, cli, cwd=ALPHA):
        return desktop_sessions.Record(id=id_, title=title, cwd=cwd, cli=cli, last=1)

    def build(self, raws, desktop, read_updated=lambda session_id: team_list.read_updated(session_id, Path("none"))):
        return team_list.build_tree(raws, "", no_ticket, read_updated, desktop=desktop_sessions.Desktop(list(desktop), set()))["nodes"]

    def test_動いていない保存ファイルの会話を_名前の規則どおりの場所に足し_点はidle(self):
        nodes = self.build([raw("alpha PL", "pl", status="busy")], [
            self.stored("local_1", "雑談", "cli-1"), self.stored("local_2", "beta PL", "cli-2", cwd=BETA)])
        self.assertEqual(outline(nodes), [
            (0, "alpha", "expanded"), (1, "alpha PL", "expanded"), (2, "雑談", "none"),
            (0, "beta", "expanded"), (1, "beta PL", "none")])
        added = find(nodes, "雑談")
        self.assertEqual((added["sessionId"], added["dot"], added["repo"]), ("cli-1", "idle", ALPHA))
        self.assertEqual(find(nodes, "beta PL")["dot"], "idle")

    def test_claude_agentsに同じsessionIdがあれば_保存ファイルの会話を足さない(self):
        nodes = self.build([raw("alpha PL", "cli-1", status="busy")], [self.stored("local_1", "別の名前", "cli-1")])
        self.assertEqual(outline(nodes), [(0, "alpha", "expanded"), (1, "alpha PL", "none")])
        self.assertEqual(find(nodes, "alpha PL")["dot"], "gray")

    def test_まだ話しかけていない会話は_desktopのidでopenableが偽_updatedAtはnull(self):
        nodes = self.build([raw("alpha PL", "pl")], [self.stored("local_1", "消した後", None)],
                           read_updated=lambda session_id: 5 if session_id == "pl" else team_list.read_updated(session_id, Path("none")))
        row = find(nodes, "消した後")
        self.assertEqual((row["sessionId"], row["openable"], row["updatedAt"]), ("desktop:local_1", False, None))
        self.assertTrue(find(nodes, "alpha PL")["openable"])
        self.assertTrue(find(nodes, "alpha")["openable"])

    def test_話しかけた会話はopenableが真(self):
        nodes = self.build([raw("alpha PL", "pl")], [self.stored("local_1", "雑談", "cli-1")])
        self.assertTrue(find(nodes, "雑談")["openable"])

    def test_保存ファイルの会話が無くても_今までと同じツリー(self):
        raws = [raw("alpha PL", "pl"), raw("t SE", "se"), raw("雑談", "chat")]
        plain = team_list.build_tree(raws, "", no_ticket)
        self.assertEqual(self.build(raws, []), plain["nodes"])
        self.assertEqual(self.build(raws, ()), plain["nodes"])

    def test_足した会話もタブの名前の辞書に入る(self):
        built = team_list.build_tree([raw("alpha PL", "pl")], "", no_ticket, desktop=desktop_sessions.Desktop([self.stored("local_1", "雑談", "cli-1")], set()))
        self.assertEqual(built["tabs"], {"alpha PL": ALPHA, "雑談": ALPHA})


ME = account_module.Account(uuid="a1", org="o1", email="me@example.com", org_name="会社", plan="Max")


class ほかのアカウントの行(unittest.TestCase):
    """今のアカウントでない会話の行を捨てる。判断は、デスクトップアプリの会話・会話の記録の持ち主・どちらも無ければ出す、の順。(ADR 0204-1)"""

    def build(self, raws, records=(), others=(), owners=None, account=ME):
        owners = owners or {}
        desktop = desktop_sessions.Desktop(list(records), set(others))
        built = team_list.build_tree(raws, "", no_ticket, desktop=desktop, owner=owners.get, account=account)
        return [n["label"] for n in walk(built["nodes"]) if n["sessionId"]]

    def stored(self, id_, cli):
        return desktop_sessions.Record(id=id_, title="止まった", cwd=ALPHA, cli=cli, last=1)

    def test_ほかのアカウントのフォルダの会話は捨て_今のアカウントのフォルダの会話は残す(self):
        rows = [raw("今", "cli-mine"), raw("他", "cli-other"), raw("不明", "cli-unknown")]
        got = self.build(rows, records=[self.stored("local_1", "cli-mine")], others=["cli-other"])
        self.assertEqual(sorted(got), ["不明", "今"])

    def test_デスクトップアプリの会話は_記録に今のアカウントのsession_ownerが入っても_保存ファイルのアカウントで決まる(self):
        rows = [raw("他", "cli-other")]
        owners = {"cli-other": ("a1", "o1")}
        self.assertEqual(self.build(rows, others=["cli-other"], owners=owners), [])

    def test_保存ファイルに無い会話は_記録のsession_ownerが今のアカウントと違えば捨てる(self):
        rows = [raw("別の組織", "s1"), raw("別のアカウント", "s2"), raw("同じ", "s3"), raw("持ち主が不明", "s4")]
        owners = {"s1": ("a1", "o2"), "s2": ("a2", "o1"), "s3": ("a1", "o1")}
        self.assertEqual(sorted(self.build(rows, owners=owners)), ["同じ", "持ち主が不明"])

    def test_アカウントが3つ以上でも_今のアカウントの会話だけが残る(self):
        rows = [raw("a1", "s1"), raw("a2", "s2"), raw("a3", "s3"), raw("a4", "s4")]
        owners = {"s1": ("a1", "o1"), "s2": ("a2", "o2"), "s3": ("a3", "o3"), "s4": ("a4", "o4")}
        for uuid, org, kept in (("a1", "o1", "a1"), ("a3", "o3", "a3"), ("a4", "o4", "a4")):
            with self.subTest(account=uuid):
                me = account_module.Account(uuid=uuid, org=org, email="e", org_name="", plan="")
                self.assertEqual(self.build(rows, owners=owners, account=me), [kept])

    def test_今のアカウントを読めなければ_何も捨てない(self):
        rows = [raw("他", "cli-other"), raw("別", "s1")]
        got = self.build(rows, others=["cli-other"], owners={"s1": ("a2", "o2")}, account=None)
        self.assertEqual(sorted(got), ["他", "別"])

    def test_止まった会話は今のアカウントの保存ファイルの会話として足される(self):
        got = self.build([], records=[self.stored("local_1", "cli-mine")])
        self.assertEqual(got, ["止まった"])


class デスクトップアプリの左の一覧に無い会話の行(unittest.TestCase):
    """今のアカウントの保存ファイルにあるのに、左の一覧に出ていない会話(hidden)。(ADR 0208-1)"""

    def test_hiddenの行はツリーに出ず_tabsには出る_同じタブの名前の行がツリーにあればそのcwdになる(self):
        rows = [raw("終えた会話", "old-1", cwd=ALPHA), raw("雑談", "old-2", cwd=ALPHA), raw("雑談", "live", cwd=BETA)]
        desktop = desktop_sessions.Desktop([], set(), frozenset({"old-1", "old-2"}))
        built = team_list.build_tree(rows, "", no_ticket, desktop=desktop, account=ME)
        self.assertEqual([n["sessionId"] for n in walk(built["nodes"]) if n["sessionId"]], ["live"])
        self.assertEqual(built["tabs"], {"終えた会話": ALPHA, "雑談": BETA})


class 出力のアカウント(unittest.TestCase):
    def run_main(self, run, get_account):
        code, out, _ = helpers.run_main(
            lambda: team_list.main(["team_list.py"], run=run, desktop=no_desktop, get_account=get_account), b"")
        self.assertEqual(code, 0)
        return json.loads(out)

    def test_accountは_labelの値(self):
        got = self.run_main(lambda a: (0, "[]", ""), lambda: ME)
        self.assertEqual(got["account"], account_module.label(ME))

    def test_アカウントを読めなければ_読めませんと出す(self):
        self.assertEqual(self.run_main(lambda a: (0, "[]", ""), lambda: None)["account"], "アカウントを読めません")

    def test_errorのときは_accountを出さない(self):
        got = self.run_main(lambda a: (1, "", "boom"), lambda: ME)
        self.assertEqual(list(got), ["error"])

    def test_mainは今のアカウントを1回だけ読み_desktopに渡す(self):
        reads, seen = [], []

        def get_account():
            reads.append(1)
            return ME

        def desktop(ids, account):
            seen.append(account)
            return desktop_sessions.Desktop([], set())

        helpers.run_main(lambda: team_list.main(["team_list.py"], run=lambda a: (0, "[]", ""), desktop=desktop,
                                                get_account=get_account), b"")
        self.assertEqual((len(reads), seen), (1, [ME]))


class 引数の差し替え(unittest.TestCase):
    def test_mainはdesktopで渡した関数を_claude_agentsのsessionIdの集まりで呼ぶ(self):
        calls = []

        def desktop(ids, account):
            calls.append(set(ids))
            return desktop_sessions.Desktop(
                [desktop_sessions.Record(id="local_1", title="止まった会話", cwd=ALPHA, cli="cli-1", last=1)], set())

        agents = json.dumps([raw("alpha PL", "pl"), raw("雑談", "chat")])
        code, out, _ = helpers.run_main(
            lambda: team_list.main(["team_list.py"], run=lambda a: (0, agents, ""), desktop=desktop, get_account=lambda: None), b"")
        self.assertEqual((code, calls), (0, [{"pl", "chat"}]))
        self.assertIn("止まった会話", [n["label"] for n in walk(json.loads(out)["nodes"])])


class 引数(unittest.TestCase):
    def test_引数のフォルダが無くても動き_nodesを出す(self):
        code, out, _ = helpers.run_main(lambda: team_list.main(["team_list.py"], run=lambda a: (0, "[]", ""), desktop=no_desktop, get_account=lambda: None), b"")
        self.assertEqual((code, json.loads(out)), (0, {"nodes": [], "tabs": {}, "account": "アカウントを読めません"}))

    def test_引数が多ければ使い方を標準エラーに出して終了コード2(self):
        code, out, err = helpers.run_main(lambda: team_list.main(["team_list.py", "a", "b"]), b"")
        self.assertEqual((code, out), (2, ""))
        self.assertIn("使い方", err)


if __name__ == "__main__":
    unittest.main()
