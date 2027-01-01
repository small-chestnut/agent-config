"""skill task-team-se の task_git.py の、git を走らせる前後の手順(打つコマンドと順)のテスト。git は、打ったコマンドを記録して決めた結果を返す偽物に替える。

仕様は docs/specs/task_git.py.md。設計は docs/tasks/0179-scriptify-team-procedures.md。
実行(この階層で): python -m unittest tests/test_task_git.py
"""
import contextlib
import importlib.util
import io
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "claude" / "skills" / "task-team-se" / "task_git.py"
spec = importlib.util.spec_from_file_location("task_git", SCRIPT)
task_git = importlib.util.module_from_spec(spec)
spec.loader.exec_module(task_git)

OK = task_git.GitResult(0, "", "")
NG = task_git.GitResult(1, "", "error")
REJECTED = task_git.GitResult(1, "!\tHEAD:refs/heads/main\t[rejected] (fetch first)\n", "error")
BRANCH = "claude/0001-a"
DIRTY_CHECK = "status --porcelain --untracked-files=no"
LOST = "既定のブランチに無いまま消えたコミット(利用者への報告に、id と題を書く):"


def out(text):
    return task_git.GitResult(0, text, "")


class FakeGit:
    """打ったコマンドを記録し、コマンドの先頭が合う答えを返す。合うものが無ければ成功。
    答えがリストなら、順に返し、最後の1つは何度でも返す。"""

    def __init__(self, answers=None):
        self.answers = {
            "remote": out("origin\n"),
            "symbolic-ref --quiet refs/remotes/origin/HEAD": out("refs/remotes/origin/main\n"),
            "symbolic-ref --quiet --short HEAD": out(BRANCH + "\n"),
            **(answers or {}),
        }
        self.calls = []

    def __call__(self, args):
        line = " ".join(args)
        self.calls.append(line)
        for prefix, answer in self.answers.items():
            if line == prefix or line.startswith(prefix + " "):
                if isinstance(answer, list):
                    return answer.pop(0) if len(answer) > 1 else answer[0]
                return answer
        return OK

    def count(self, prefix):
        return sum(1 for line in self.calls if line.startswith(prefix))

    def position(self, line):
        return self.calls.index(line)


class TaskGitTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.draft = self.root / "draft.md"
        self.draft.write_text("# 題\n\nステータス: 未着手\n", encoding="utf-8")

    def run_command(self, git, *argv):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = task_git.main(list(argv), git=git, root=self.root)
        return code, stdout.getvalue(), stderr.getvalue()

    def number_ticket(self, git):
        return self.run_command(git, "number-ticket", "new-name", str(self.draft))

    def test_番号はリモートの既定のブランチの履歴にある消したものも含むチケットの最大の番号の次になる(self):
        git = FakeGit({"-c core.quotePath=false log": out(
            "\ndocs/tasks/0007-gone.md\n\ndocs/tasks/0002-a/画面.png\ndocs/tasks/README.md\n")})

        code, stdout, _ = self.number_ticket(git)

        self.assertEqual((code, stdout), (0, "0008-new-name\n"))
        self.assertTrue(next(line for line in git.calls if " log " in line).endswith("origin/main -- docs/tasks"))
        ticket = (self.root / "docs" / "tasks" / "0008-new-name.md").read_text(encoding="utf-8")
        self.assertEqual(ticket, "# 0008-new-name 題\n\nステータス: 未着手\n")

    def test_番号を振ったpushが断られたらfetchからやり直して番号を振り直す(self):
        git = FakeGit({
            "-c core.quotePath=false log": [out("docs/tasks/0001-a.md\n"), out("docs/tasks/0002-b.md\n")],
            "push": [REJECTED, OK],
        })

        code, stdout, _ = self.number_ticket(git)

        self.assertEqual((code, stdout), (0, "0003-new-name\n"))
        self.assertEqual((git.count("fetch"), git.count("push")), (2, 2))

    def test_pushが5回断られたら済まなかったとする(self):
        git = FakeGit({"push": REJECTED})

        code, stdout, stderr = self.run_command(git, "revert-merge", "abc")

        self.assertEqual((code, stdout), (1, ""))
        self.assertEqual((git.count("fetch"), git.count("push")), (5, 5))
        self.assertIn("fetch first", stderr)

    def test_作業ブランチが無ければリモートの既定のブランチから上流なしで切る(self):
        git = FakeGit({"show-ref": NG})

        code, _, _ = self.run_command(git, "start-task", "0001-a")

        self.assertEqual(code, 0)
        self.assertIn(f"switch --no-track -c {BRANCH} origin/main", git.calls)

    def test_ローカルに作業ブランチがあれば移って既定のブランチを取り込む(self):
        git = FakeGit()

        code, _, _ = self.run_command(git, "start-task", "0001-a")

        self.assertEqual(code, 0)
        self.assertLess(git.position(f"switch {BRANCH}"), git.position("merge --no-edit origin/main"))

    def test_リモートにだけタスク名の入ったブランチがあれば移って既定のブランチを取り込まない(self):
        git = FakeGit({"show-ref": NG, "ls-remote": out("abc\trefs/heads/main\ndef\trefs/heads/other/0001-a\n")})

        code, _, _ = self.run_command(git, "start-task", "0001-a")

        self.assertEqual(code, 0)
        self.assertIn("switch -c other/0001-a --track origin/other/0001-a", git.calls)
        self.assertEqual(git.count("merge "), 0)

    def test_移る前に居たブランチを移った後に消す(self):
        git = FakeGit({"symbolic-ref --quiet --short HEAD": out("claude/wip\n")})

        code, stdout, _ = self.run_command(git, "start-task", "0001-a")

        self.assertEqual(code, 0)
        self.assertLess(git.position(f"switch {BRANCH}"), git.position("branch -d claude/wip"))
        self.assertIn("claude/wip", stdout)

    def test_マージのpushが断られたらfetchからやり直す(self):
        git = FakeGit({"push": [REJECTED, OK], "rev-parse HEAD": out("abc123\n")})

        code, stdout, _ = self.run_command(git, "merge-task", "0001-a")

        self.assertEqual((code, stdout), (0, "abc123\n"))
        self.assertEqual((git.count("fetch"), git.count("merge --no-ff"), git.count("push")), (2, 2, 2))

    def test_マージがぶつかったらやめて作業ブランチに既定のブランチを取り込み終了コード2で終わる(self):
        git = FakeGit({"merge --no-ff": NG, "merge --no-edit": NG, "ls-files --unmerged": out("100644 a 1\ta.txt\n")})

        code, _, _ = self.run_command(git, "merge-task", "0001-a")

        self.assertEqual(code, 2)
        self.assertLess(git.position("merge --abort"), git.position(f"switch {BRANCH}"))
        self.assertLess(git.position(f"switch {BRANCH}"), git.position("merge --no-edit origin/main"))
        self.assertEqual(git.count("push"), 0)

    def test_delete_branchに既定のブランチを渡すと何も消さずに済まなかったとする(self):
        git = FakeGit({"ls-remote": out("abc\trefs/heads/main\n")})

        code, stdout, stderr = self.run_command(git, "delete-branch", "main")

        self.assertEqual((code, stdout), (1, ""))
        self.assertIn("main", stderr)
        self.assertEqual((git.count("branch"), git.count("push")), (0, 0))

    def test_delete_branchは消すブランチのコミットの一覧を読めなければ何も消さずに済まなかったとする(self):
        git = FakeGit({"ls-remote": out(f"abc\trefs/heads/{BRANCH}\n"), "log": NG})

        code, stdout, _ = self.run_command(git, "delete-branch", BRANCH)

        self.assertEqual((code, stdout), (1, ""))
        self.assertEqual((git.count("branch"), git.count("push")), (0, 0))

    def test_delete_branchは片方だけ消せなかったら残った場所にあるコミットを消えたコミットに書かない(self):
        local, remote = f"refs/heads/{BRANCH}", "abc"
        log = "log --format=%h %s"
        upstream = "--not refs/remotes/origin/main"
        logs = {
            f"{log} {local} {upstream} {remote}": out("111 ローカルだけ\n"),
            f"{log} {remote} {upstream} {local}": out("222 リモートだけ\n"),
            "log": out("111 ローカルだけ\n222 リモートだけ\n333 両方\n"),
        }
        for failed, gone in (("push", "111 ローカルだけ"), ("branch -D", "222 リモートだけ")):
            with self.subTest(failed=failed):
                git = FakeGit({"ls-remote": out(f"{remote}\t{local}\n"), **logs, failed: NG})

                code, stdout, _ = self.run_command(git, "delete-branch", BRANCH)

                self.assertEqual(code, 0)
                self.assertIn("消せなかった", stdout)
                self.assertTrue(stdout.endswith(f"{LOST}\n{gone}\n"), stdout)

    def test_reopen_taskはリモートの前の作業ブランチがマージ済みでなければ消さない(self):
        git = FakeGit({"ls-remote": out(f"abc\trefs/heads/{BRANCH}\n"), "merge-base --is-ancestor": NG})

        code, stdout, _ = self.run_command(git, "reopen-task", BRANCH, "rev1", "del1")

        self.assertEqual((code, git.count("push")), (0, 0))
        self.assertIn("merge-base --is-ancestor abc refs/remotes/origin/main", git.calls)
        self.assertIn("マージしていない", stdout)

    def test_マージのrevertのpushが断られたらfetchからやり直す(self):
        git = FakeGit({"push": [REJECTED, OK], "rev-parse HEAD": out("def456\n")})

        code, stdout, _ = self.run_command(git, "revert-merge", "abc")

        self.assertEqual((code, stdout), (0, "def456\n"))
        self.assertEqual((git.count("fetch"), git.count("revert --no-edit -m 1 abc"), git.count("push")), (2, 2, 2))

    def test_revertしたタスクを新しい作業ブランチに戻して前の名前にする(self):
        git = FakeGit({"ls-remote": out(f"abc\trefs/heads/{BRANCH}\n")})

        code, _, _ = self.run_command(git, "reopen-task", BRANCH, "rev1", "del1")

        self.assertEqual(code, 0)
        steps = [
            f"switch --no-track -c {BRANCH}-reopen origin/main",
            "revert --no-edit rev1",
            "revert --no-edit del1",
            f"branch -d {BRANCH}",
            f"push --porcelain origin --delete {BRANCH}",
            f"branch -m {BRANCH}-reopen {BRANCH}",
        ]
        self.assertEqual([line for line in git.calls if line in steps], steps)

    def test_どのサブコマンドも強制のpushをしない(self):
        pushes = []
        for argv in self.all_commands():
            git = FakeGit({"push": [REJECTED, OK], "ls-remote": out(f"abc\trefs/heads/{BRANCH}\n")})
            self.run_command(git, *argv)
            pushes += [line.split() for line in git.calls if line.startswith("push")]

        self.assertTrue(pushes)
        for words in pushes:
            forced = [w for w in words if w.startswith(("--force", "-f", "--mirror", "+"))]
            self.assertEqual(forced, [], words)

    def test_コミットしていない変更があればgitの操作をせずに止める(self):
        for argv in self.all_commands():
            git = FakeGit({"status": out(" M a.txt\n")})

            code, _, stderr = self.run_command(git, *argv)

            self.assertEqual((code, git.calls), (1, [DIRTY_CHECK]), argv)
            self.assertIn("コミットしていない変更", stderr)

    def assert_only_usage(self, argv):
        git = FakeGit()

        code, stdout, stderr = self.run_command(git, *argv)

        self.assertEqual((code, stdout, git.calls), (1, "", []), argv)
        self.assertIn("使い方:", stderr)

    def test_どのサブコマンドもハイフンで始まる引数があればgitを走らせずに使い方を出す(self):
        commands = [*self.all_commands(), ["number-ticket", "new-name", str(self.draft), "--dir", "docs/tasks"]]
        for option in ("--help", "-h"):
            self.assert_only_usage([option])
            for argv in commands:
                self.assert_only_usage([argv[0], option])
                self.assert_only_usage([*argv, option])
                for place in range(1, len(argv)):
                    self.assert_only_usage([*argv[:place], option, *argv[place + 1:]])

    def test_タスク名に番号が無ければgitを走らせずに使い方を出す(self):
        for command in ("start-task", "merge-task"):
            for task in ("help", ""):
                self.assert_only_usage([command, task])

    def test_ほかのリポジトリの形のタスク名でもマージする(self):
        git = FakeGit()

        code, _, stderr = self.run_command(git, "merge-task", "管理番号3989（R-2129）")

        self.assertEqual((code, git.count("push")), (0, 1), stderr)

    def all_commands(self):
        return [
            ["number-ticket", "new-name", str(self.draft)],
            ["start-task", "0001-a"],
            ["merge-task", "0001-a"],
            ["delete-branch", BRANCH],
            ["revert-merge", "abc"],
            ["reopen-task", BRANCH, "rev1", "del1"],
        ]


if __name__ == "__main__":
    unittest.main()
