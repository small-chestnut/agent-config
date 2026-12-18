"""claude/vscode-team-list/changed_files.py が、git の出力から、変えたファイルのフォルダの形のツリーを作るテスト。

仕様は docs/specs/changed_files.py.md。(ADR 0201-4)
git とファイルは関数の引数で差し替える(偽の git・偽の行数)ので、ファイルにも git にも触らない small。
実行(この階層で): python -m unittest tests/test_changed_files.py
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import run_main

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import changed_files

NUMSTAT = "3\t1\tsrc/b.py\0-\t-\timg/a.png\0" + "0\t5\tsrc/a/x.py\0"
UNTRACKED = "new/z.txt\0README2.md\0"
LINES = {"new/z.txt": 7, "README2.md": 2}


def fake_git(replies=None):
    """コマンドの最初の語(と symbolic-ref・merge-base・rev-parse・diff・ls-files)から、(終了コード, 標準出力, 標準エラー) を返す偽の git。"""
    table = {"symbolic-ref": (0, "refs/remotes/origin/develop\n", ""), "merge-base": (0, "abc123\n", ""),
             "rev-parse": (0, "head999\n", ""), "diff": (0, NUMSTAT, ""), "ls-files": (0, UNTRACKED, "")}
    table.update(replies or {})
    calls = []

    def run(args):
        calls.append(list(args))
        return table[args[0]]
    run.calls = calls
    return run


def build(run=None, lines=LINES):
    return changed_files.build_changes(run or fake_git(), lambda path: lines.get(path, 0))


def outline(nodes, depth=0):
    flat = []
    for n in nodes:
        flat.append((depth, n["path"], n.get("added"), n.get("removed")))
        flat.extend(outline(n.get("children", []), depth + 1))
    return flat


class ツリーの作り方(unittest.TestCase):
    def test_フォルダが先で名前の順_ファイルは足した行と消した行_新しいファイルは行の数だけ足した行(self):
        result = build()
        self.assertEqual(outline(result["nodes"]), [
            (0, "img", None, None), (1, "img/a.png", 0, 0),
            (0, "new", None, None), (1, "new/z.txt", 7, 0),
            (0, "src", None, None), (1, "src/a", None, None), (2, "src/a/x.py", 0, 5), (1, "src/b.py", 3, 1),
            (0, "README2.md", 2, 0),
        ])

    def test_合計とbaseと_ラベルはフォルダ名かファイル名(self):
        result = build()
        self.assertEqual((result["base"], result["added"], result["removed"]), ("abc123", 12, 6))
        src = next(n for n in result["nodes"] if n["path"] == "src")
        self.assertEqual((src["label"], src["children"][0]["label"], src["children"][1]["label"]), ("src", "a", "b.py"))
        self.assertEqual(set(src), {"label", "path", "children"})
        self.assertEqual(set(src["children"][1]), {"label", "path", "added", "removed"})

    def test_変えたファイルが無ければ_ノードは空で合計は0(self):
        result = build(fake_git({"diff": (0, "", ""), "ls-files": (0, "", "")}))
        self.assertEqual((result["nodes"], result["added"], result["removed"]), ([], 0, 0))

    def test_名前の順は_大文字と小文字を区別しない(self):
        result = build(fake_git({"diff": (0, "1\t0\tb.py\0" + "1\t0\tA.py\0" + "1\t0\tc.py\0", ""), "ls-files": (0, "", "")}))
        self.assertEqual([n["path"] for n in result["nodes"]], ["A.py", "b.py", "c.py"])

    def test_日本語の名前や空白のあるパスも_そのまま(self):
        result = build(fake_git({"diff": (0, "1\t0\t仕様/設計 書.md\0", ""), "ls-files": (0, "", "")}))
        self.assertEqual(outline(result["nodes"]), [(0, "仕様", None, None), (1, "仕様/設計 書.md", 1, 0)])


class 始めたとき(unittest.TestCase):
    def test_既定のブランチはorigin_HEADの指す先_その先とHEADのmerge_baseが始めたとき(self):
        run = fake_git()
        build(run)
        self.assertEqual(run.calls[0], ["symbolic-ref", "refs/remotes/origin/HEAD"])
        self.assertEqual(run.calls[1], ["merge-base", "HEAD", "refs/remotes/origin/develop"])
        self.assertEqual(run.calls[2][:1], ["diff"])
        for word in ("--numstat", "--no-renames", "--relative", "abc123"):
            self.assertIn(word, run.calls[2])
        self.assertEqual(run.calls[3][0], "ls-files")
        for word in ("--others", "--exclude-standard"):
            self.assertIn(word, run.calls[3])

    def test_origin_HEADが無ければmain(self):
        run = fake_git({"symbolic-ref": (1, "", "fatal: no such ref")})
        build(run)
        self.assertEqual(run.calls[1], ["merge-base", "HEAD", "main"])

    def test_merge_baseが無ければHEAD(self):
        run = fake_git({"merge-base": (1, "", "")})
        result = build(run)
        self.assertEqual(result["base"], "head999")
        self.assertEqual(run.calls[2], ["rev-parse", "HEAD"])
        self.assertIn("head999", run.calls[3])

    def test_HEADも無ければerror(self):
        result = build(fake_git({"merge-base": (1, "", ""), "rev-parse": (128, "", "fatal: bad revision 'HEAD'\n")}))
        self.assertEqual(list(result), ["error"])
        self.assertIn("HEAD", result["error"])


class gitが失敗したとき(unittest.TestCase):
    def test_diffが失敗したら_標準エラーの最初の1行をerrorにする(self):
        result = build(fake_git({"diff": (128, "", "fatal: not a git repository (or any parent)\nhint: x\n")}))
        self.assertEqual(result, {"error": "git diff が失敗しました(終了コード 128): fatal: not a git repository (or any parent)"})

    def test_ls_filesが失敗してもerror(self):
        result = build(fake_git({"ls-files": (1, "", "boom\n")}))
        self.assertEqual(list(result), ["error"])

    def test_gitが無い_動かせないときもerror(self):
        def missing(args):
            raise changed_files.GitError("git が見つかりません")
        self.assertEqual(build(missing), {"error": "git が見つかりません"})


class 引数と出力(unittest.TestCase):
    def run_main(self, argv, run_in=None):
        return run_main(lambda: changed_files.main(argv, run_in or (lambda folder, args: fake_git()(args)),
                                                           lambda folder, path: 0), b"")

    def test_引数が1つでなければ使い方を標準エラーに出して終了コード2(self):
        for argv in (["changed_files.py"], ["changed_files.py", "a", "b"]):
            with self.subTest(argv=argv):
                code, out, err = self.run_main(argv)
                self.assertEqual((code, out), (2, ""))
                self.assertIn("使い方", err)

    def test_JSONを1行で出して終了コード0(self):
        code, out, _ = self.run_main(["changed_files.py", "C:/work"])
        self.assertEqual(code, 0)
        self.assertEqual(out.count("\n"), 1)
        self.assertEqual(json.loads(out)["base"], "abc123")

    def test_gitが失敗してもerrorを出して終了コード0(self):
        def failing(folder, args):
            raise changed_files.GitError("git が見つかりません\n2行目")
        code, out, _ = self.run_main(["changed_files.py", "C:/work"], failing)
        self.assertEqual((code, json.loads(out)), (0, {"error": "git が見つかりません 2行目"}))

    def test_gitのコマンドには_フォルダを渡す(self):
        folders = []
        self.run_main(["changed_files.py", "C:/work"], lambda folder, args: folders.append(folder) or fake_git()(args))
        self.assertEqual(set(folders), {"C:/work"})


if __name__ == "__main__":
    unittest.main()
