"""skill task-team-se の task_git.py を、裸のリモートとその clone で実際に動かすテスト。

仕様は docs/specs/task_git.py.md。設計は docs/tasks/0179-scriptify-team-procedures.md。
実行(この階層で): python -m unittest tests/medium_test_task_git.py
"""
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import make_remote_and_clone

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "claude" / "skills" / "task-team-se" / "task_git.py"
BRANCH = "claude/0001-a"


class TaskGitTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.env, self.remote, self.work = make_remote_and_clone(self.root, "work")
        self.commit("README.md", "a\n")
        self.git("push", "origin", "HEAD:main")

    def git(self, *args, cwd=None):
        return subprocess.run(["git", *args], cwd=cwd or self.work, env=self.env, check=True,
                              capture_output=True, encoding="utf-8").stdout.strip()

    def commit(self, name, text):
        path = self.work / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        self.git("add", "--", name)
        self.git("commit", "-m", name)

    def run_script(self, *argv):
        return subprocess.run([sys.executable, str(SCRIPT), *argv], cwd=self.work, env=self.env,
                              capture_output=True, check=False, encoding="utf-8")

    def make_work_branch(self):
        self.git("switch", "-c", BRANCH)
        self.commit("a.txt", "a\n")
        self.git("push", "origin", BRANCH)

    def number_new_ticket(self):
        draft = self.root / "draft.md"
        draft.write_text("# 題\n\nステータス: 未着手\n", encoding="utf-8")
        return self.run_script("number-ticket", "new-name", str(draft))

    def remote_branches(self):
        return self.git("for-each-ref", "--format=%(refname:short)", "refs/heads", cwd=self.remote).splitlines()

    def local_branches(self):
        return self.git("for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines()

    def delete_branch_everywhere(self):
        """delete-branch で作業ブランチがローカルとリモートの両方から消えることを確かめ、標準出力を返す。"""
        result = self.run_script("delete-branch", BRANCH)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(BRANCH, self.local_branches())
        self.assertNotIn(BRANCH, self.remote_branches())
        return result.stdout

    def test_番号を振ったチケットがリモートの既定のブランチに載り動かす前のブランチに戻る(self):
        self.commit("docs/tasks/0003-old.md", "# 0003-old 古い\n")
        self.git("rm", "-q", "docs/tasks/0003-old.md")
        self.git("commit", "-m", "remove")
        self.git("push", "origin", "HEAD:main")
        self.git("switch", "-c", "claude/wip")
        result = self.number_new_ticket()

        self.assertEqual((result.returncode, result.stdout), (0, "0004-new-name\n"), result.stderr)
        self.assertEqual(self.git("show", "main:docs/tasks/0004-new-name.md", cwd=self.remote),
                         "# 0004-new-name 題\n\nステータス: 未着手")
        self.assertEqual(self.git("branch", "--show-current"), "claude/wip")

    def test_docs_adrのファイルの番号がチケットの履歴の番号より大きければADRの番号の次を振る(self):
        self.commit("docs/tasks/0003-old.md", "# 0003-old 古い\n")
        self.commit("docs/adr/0007-1-decision.md", "# 0007-1 決定\n")
        self.git("push", "origin", "HEAD:main")
        result = self.number_new_ticket()

        self.assertEqual((result.returncode, result.stdout), (0, "0008-new-name\n"), result.stderr)

    def test_作業ブランチを既定のブランチにno_ffでマージしてpushしマージのコミットを出す(self):
        self.make_work_branch()

        result = self.run_script("merge-task", "0001-a")

        self.assertEqual(result.returncode, 0, result.stderr)
        merged = self.git("rev-parse", "main", cwd=self.remote)
        self.assertEqual(result.stdout, merged + "\n")
        self.assertEqual(len(self.git("rev-list", "--parents", "-n", "1", merged, cwd=self.remote).split()), 3)
        self.assertEqual(self.git("log", "-1", "--format=%s", "main", cwd=self.remote),
                         "0001-a: 作業ブランチを既定のブランチにマージする")

    def test_マージした作業ブランチをローカルとリモートから消す(self):
        self.make_work_branch()
        self.assertEqual(self.run_script("merge-task", "0001-a").returncode, 0)
        self.git("switch", BRANCH)

        self.assertNotIn("消えたコミット", self.delete_branch_everywhere())

    def test_マージしていない作業ブランチもローカルとリモートから消し消えたコミットのidと題を出す(self):
        self.make_work_branch()
        lost = self.git("log", "-1", "--format=%h %s")

        stdout = self.delete_branch_everywhere()

        self.assertTrue(stdout.endswith(
            f"既定のブランチに無いまま消えたコミット(利用者への報告に、id と題を書く):\n{lost}\n"), stdout)


if __name__ == "__main__":
    unittest.main()
