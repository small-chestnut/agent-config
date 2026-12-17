"""claude/hooks/push_after_ticket_commit.py が、チケットのコミットの後に push するテスト。

仕様は docs/specs/push_after_ticket_commit.py.md。
git は関数の引数で差し替える(偽の git)ので、1つのプロセスのメモリだけで終わる small。
実行(この階層で): python -m unittest discover -s tests
"""
import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

hook = helpers.load_hook("push_after_ticket_commit")

TICKET = "# 0001-x\n\nステータス: 実装中\n"
NOT_TICKET = "# メモ\n"
LATE_STATUS = "1\n2\n3\n4\n5\nステータス: 実装中\n"
# git push --porcelain の出力。頭の1字が、空白は進めた・* は新しいブランチ・= は送るものが無い
PUSHED = "To origin\n \trefs/heads/work:refs/heads/work\tabc..def\nDone"
CREATED = "To origin\n*\trefs/heads/work:refs/heads/work\t[new branch]\nDone"
UP_TO_DATE = "To origin\n=\trefs/heads/work:refs/heads/work\t[up to date]\nDone"


class 偽のgit:
    """呼ばれた (引数, 作業ツリー) を記録し、リポジトリの状態を答える。"""

    def __init__(self, changed=(("M", "docs/tasks/0001-x.md"),), files=None, branch="work",
                 remotes=("origin",), upstream=True, push_result=(0, PUSHED), times=None,
                 unreadable=()):
        self.changed, self.branch, self.remotes = changed, branch, remotes
        self.files = {"HEAD:docs/tasks/0001-x.md": TICKET} if files is None else files
        self.upstream, self.push_result = upstream, push_result
        self.times, self.unreadable = times or {}, unreadable
        self.calls = []
        self.quote_path_off = False

    def __call__(self, args, cwd):
        self.calls.append((args, cwd))
        self.quote_path_off = args[:2] == ["-c", "core.quotePath=false"]
        if self.quote_path_off:
            args = args[2:]
        if args[0] == "log":
            assert args == ["log", "-1", "--format=%ct"], args
            if cwd in self.unreadable:
                return 128, "fatal: not a git repository"
            return 0, str(self.times.get(cwd, 100))
        if args[0] == "symbolic-ref":
            return (0, self.branch) if self.branch else (1, "")
        if args[0] == "diff-tree":
            return 0, "\n".join(f"{s}\t{p}" for s, p in self.changed)
        if args[0] == "show":
            text = self.files.get(args[1])
            return (0, text) if text is not None else (128, "fatal")
        if args[0] == "remote":
            return 0, "\n".join(self.remotes)
        if args[0] == "rev-parse":
            return (0, "origin/work") if self.upstream else (128, "fatal")
        if args[0] == "push":
            return self.push_result
        raise AssertionError(args)

    def pushes(self):
        return [(a, c) for a, c in self.calls if a[0] == "push"]


CWD = os.path.join(os.sep, "repo")


def under(*names):
    return os.path.join(CWD, *names)


def run(command, git, tool="Bash"):
    event = {"tool_name": tool, "tool_input": {"command": command}, "cwd": CWD}
    return hook.push_message(event, git)


class チケットのコミットの後のpush(unittest.TestCase):
    def test_チケットを足したコミットの後に作業ブランチをpushする(self):
        git = 偽のgit(changed=(("A", "docs/tasks/0001-x.md"),))
        message = run("git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], CWD)])
        self.assertEqual(message, "チケットのコミットを origin/work へ push した。")

    def test_git_Cで指した作業ツリーのHEADを見てpushする(self):
        git = 偽のgit()
        run("git -C x commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], under("x"))])
        self.assertTrue(all(c == os.path.join(CWD, "x") for _, c in git.calls))

    def test_cdが引き継がれたcwdではcdの行き先をたどり直さずにcwdの作業ツリーをpushする(self):
        git = 偽のgit(times={CWD: 200, under(".."): 100})
        message = run("cd .. && git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], CWD)])
        self.assertEqual(message, "チケットのコミットを origin/work へ push した。")

    def test_cdが引き継がれないときはcwdからcdの行き先をたどった作業ツリーをpushする(self):
        git = 偽のgit(times={under("x"): 200})
        run('cd "x" && git commit -m y', git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], under("x"))])
        git = 偽のgit(times={under("y", "z"): 200})
        run("Set-Location -Path 'y'; cd z; git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], under("y", "z"))])
        git = 偽のgit(times={under("z"): 200, under("y", "z"): 100})
        run("Set-Location -Path 'y'; cd z; git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], CWD)])

    def test_候補のHEADのコミットの日時が同じならcwdの作業ツリーをpushする(self):
        git = 偽のgit(times={CWD: 100, under("x"): 100})
        run("cd x && git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], CWD)])

    def test_HEADのコミットを読めない候補は除きcwdの作業ツリーをpushする(self):
        git = 偽のgit(times={under("x"): 999}, unreadable=(under("x"),))
        run("cd x && git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], CWD)])

    def test_行き先の無いフォルダを移るコマンドがあればcwdの作業ツリーだけを見る(self):
        git = 偽のgit(times={under("x"): 999})
        run("cd x; popd; git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], CWD)])
        self.assertNotIn(under("x"), [c for _, c in git.calls])

    def test_リモートのブランチが既にHEADと同じならpushしたと知らせず送るコミットが無いと知らせる(self):
        git = 偽のgit(push_result=(0, UP_TO_DATE))
        message = run("git commit -m y", git)
        self.assertEqual(message, f"チケットのコミットを push しなかった。{CWD} の work に、origin/work へ送るコミットが無い。")

    def test_ヒアドキュメントやヒア文字列の本文と引用符の中にだけgit_commitがあるコマンドの後には何もしない(self):
        commands = [
            ("python - <<'EOF'\ngit commit -m y\nEOF", "Bash"),
            ("cat <<-EOF\n\tgit commit -m y\n\tEOF", "Bash"),
            ("$x = @'\ngit commit -m y\n'@\nWrite-Output $x", "PowerShell"),
            ('echo "git commit"', "Bash"),
            ('echo "x && git commit -m y"', "Bash"),
        ]
        for command, tool in commands:
            git = 偽のgit()
            self.assertIsNone(run(command, git, tool), command)
            self.assertEqual(git.calls, [], command)

    def test_ヒアドキュメントの後に続けて走らせたgit_commitの後にはpushする(self):
        git = 偽のgit(times={CWD: 200})
        command = "cd .. && python - <<'EOF'\nprint('cd x; git commit')\nEOF\ngit add a.md && git commit -m y"
        message = run(command, git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain"], CWD)])
        self.assertEqual(message, "チケットのコミットを origin/work へ push した。")

    def test_日本語の名前のチケットをコミットしてもpushする(self):
        path = "docs/tasks/0001-日本語.md"
        git = 偽のgit(changed=(("A", path),), files={f"HEAD:{path}": TICKET})
        run("git commit -m y", git)
        diff_tree = [a for a, _ in git.calls if "diff-tree" in a]
        self.assertEqual(diff_tree[0][:3], ["-c", "core.quotePath=false", "diff-tree"])
        self.assertEqual(len(git.pushes()), 1)

    def test_チケットを消したコミットの後にもpushする(self):
        git = 偽のgit(changed=(("D", "docs/tasks/0001-x.md"),),
                      files={"HEAD~1:docs/tasks/0001-x.md": TICKET})
        run("git commit -m y", git)
        self.assertEqual(len(git.pushes()), 1)

    def test_ステータスの行が冒頭5行目にあるmdはチケットと見る(self):
        git = 偽のgit(files={"HEAD:docs/tasks/0001-x.md": "1\n2\n3\n4\nステータス: 実装中\n"})
        run("git commit -m y", git)
        self.assertEqual(len(git.pushes()), 1)

    def test_ステータスの行が6行目にあるmdはチケットと見ない(self):
        git = 偽のgit(files={"HEAD:docs/tasks/0001-x.md": LATE_STATUS})
        self.assertIsNone(run("git commit -m y", git))
        self.assertEqual(git.pushes(), [])

    def test_上流の無いブランチではリモートとHEADを指してpushする(self):
        git = 偽のgit(upstream=False, push_result=(0, CREATED))
        message = run("git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain", "-u", "origin", "HEAD"], CWD)])
        self.assertEqual(message, "チケットのコミットを origin/work へ push した。")

    def test_originが無ければgit_remoteの1行目のリモートへpushする(self):
        git = 偽のgit(upstream=False, remotes=("backup", "other"))
        run("git commit -m y", git)
        self.assertEqual(git.pushes(), [(["push", "--porcelain", "-u", "backup", "HEAD"], CWD)])

    def test_チケットに触れないコミットの後にはpushしない(self):
        git = 偽のgit(changed=(("M", "src/a.py"),))
        self.assertIsNone(run("git commit -m y", git))
        git = 偽のgit(changed=(("M", "docs/memo.md"),), files={"HEAD:docs/memo.md": NOT_TICKET})
        self.assertIsNone(run("git commit -m y", git))
        self.assertEqual(git.pushes(), [])

    def test_リモートの無いリポジトリではpushしない(self):
        git = 偽のgit(remotes=())
        self.assertIsNone(run("git commit -m y", git))
        self.assertEqual(git.pushes(), [])

    def test_ブランチに居ないHEADではpushしない(self):
        git = 偽のgit(branch="")
        self.assertIsNone(run("git commit -m y", git))
        self.assertEqual(git.pushes(), [])

    def test_git_commitでないコマンドの後には何もしない(self):
        for command in ("git status", "git push", "ls"):
            git = 偽のgit()
            self.assertIsNone(run(command, git))
            self.assertEqual(git.calls, [])
        git = 偽のgit()
        self.assertIsNone(hook.push_message({"tool_name": "Read", "tool_input": {"command": "git commit"}}, git))
        self.assertEqual(git.calls, [])

    def test_pushに失敗したらgitの出力をClaudeに知らせる(self):
        git = 偽のgit(push_result=(1, "rejected: non-fast-forward"))
        message = run("git commit -m y", git)
        self.assertEqual(message, "チケットのコミットの push に失敗した:\nrejected: non-fast-forward")


if __name__ == "__main__":
    unittest.main()
