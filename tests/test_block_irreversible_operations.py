"""claude/hooks/block_irreversible_operations.py が、取り返しのつかない操作を止め、設定ファイルの書き換えとリモートの履歴を書き換える push を聞くテスト。

仕様は docs/specs/block_irreversible_operations.py.md。(ADR 0190-4)
フックの main() を同じプロセスの中で呼び(標準入出力を差し替える)、ファイルにも git にも触らないので、small。
実行(この階層で): python -m unittest tests/test_block_irreversible_operations.py
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

hook = helpers.load_hook("block_irreversible_operations")


def run(tool_name: str, tool_input: dict) -> dict | None:
    """フックを動かし、標準出力の JSON の hookSpecificOutput(何も出さなければ None)を返す。終了コードは 0。"""
    event = json.dumps({"tool_name": tool_name, "tool_input": tool_input}).encode("utf-8")
    code, out, _ = helpers.run_main(hook.main, event)
    assert code == 0
    return json.loads(out)["hookSpecificOutput"] if out else None


def decision(tool_name: str, tool_input: dict) -> str | None:
    found = run(tool_name, tool_input)
    return found["permissionDecision"] if found else None


class 取り返しのつかない操作を止める(unittest.TestCase):
    def test_止める例(self):
        cases = [
            ("Bash", {"command": "rm -rf x"}),
            ("Bash", {"command": "cd a && rm -r b"}),
            ("Bash", {"command": "git stash drop"}),
            ("PowerShell", {"command": "Remove-Item -Recurse x"}),
            ("PowerShell", {"command": "git clean -fd"}),
        ]
        for tool, tool_input in cases:
            with self.subTest(tool=tool, tool_input=tool_input):
                self.assertEqual(decision(tool, tool_input), "deny")

    def test_止めるときの理由に当たった規則と代わりの手を書く(self):
        reason = run("Bash", {"command": "rm -rf x"})["permissionDecisionReason"]
        self.assertEqual(
            reason,
            "取り返しのつかない操作なので止めた(当たった規則: Bash(rm -r*))。消すなら `trash` を使う。"
            "それでも要る操作なら、利用者に、自分で実行してもらう。")

    def test_変更を捨てるgitの操作は何も出さない(self):
        """ADR 0214-2"""
        for tool in ("Bash", "PowerShell"):
            for command in ("git restore x", "git reset --hard", "git checkout -- x"):
                with self.subTest(tool=tool, command=command):
                    self.assertIsNone(run(tool, {"command": command}))

    def test_設定ファイルを書くときは聞く(self):
        reason = "Claude Code の設定(許可の規則・フックなど)を変える操作なので、利用者に確かめる(当たった規則: {rule})。"
        cases = [
            ("Edit", {"file_path": "/work/repo/.claude/settings.json"}, "Edit(**/.claude/settings.json)"),
            ("Write", {"file_path": "C:\\work\\repo\\.claude\\settings.local.json"}, "Edit(**/.claude/settings.local.json)"),
            ("MultiEdit", {"file_path": str(Path.home() / ".claude" / "settings.json")}, "Edit(~/.claude/settings.json)"),
            ("NotebookEdit", {"notebook_path": "/work/repo/.claude/settings.json"}, "Edit(**/.claude/settings.json)"),
        ]
        for tool, tool_input, rule in cases:
            with self.subTest(tool=tool, tool_input=tool_input):
                found = run(tool, tool_input)
                self.assertEqual(found["permissionDecision"], "ask")
                self.assertEqual(found["permissionDecisionReason"], reason.format(rule=rule))

    def test_止める規則と聞く規則の両方に当たれば止める(self):
        self.assertEqual(decision("Bash", {"command": "git push --force-with-lease; rm -r y"}), "deny")

    def test_force_pushは書き方に関わらず止めて当たった引数を理由に書く(self):
        both = [
            ("git push origin main --force", "--force"),
            ("git -C repo push --force", "--force"),
            ("git push -f", "-f"),
            ("git push -fu origin x", "-fu"),
            ("git push --force>log", "--force"),
            ("2>/dev/null git push --force", "--force"),
            ("git push origin +main", "+main"),
            ("git push --mirror", "--mirror"),
            ("git push --prune origin", "--prune"),
            ("git push -df origin x", "-df"),
            ("git push --force-with-lease; git push -f", "-f"),
        ]
        cases = [(tool, *case) for tool in ("Bash", "PowerShell") for case in both]
        cases.append(("PowerShell", "Get-ChildItem C:\\x\\; git push --force origin main", "--force"))
        for tool, command, arg in cases:
            with self.subTest(tool=tool, command=command):
                found = run(tool, {"command": command})
                self.assertEqual(found["permissionDecision"], "deny")
                self.assertEqual(found["permissionDecisionReason"],
                                 f"リモートの履歴を消す push なので止めた(当たった引数: {arg})。"
                                 "履歴の書き換えを頼まれたら `--force-with-lease` を使う。")

    def test_force_with_leaseはどの位置でも聞く(self):
        cases = [
            ("git push --force-with-lease origin x", "--force-with-lease"),
            ("git push origin x --force-with-lease", "--force-with-lease"),
            ("git -C repo push origin x --force-with-lease=x", "--force-with-lease=x"),
        ]
        for tool in ("Bash", "PowerShell"):
            for command, arg in cases:
                with self.subTest(tool=tool, command=command):
                    found = run(tool, {"command": command})
                    self.assertEqual(found["permissionDecision"], "ask")
                    self.assertEqual(found["permissionDecisionReason"],
                                     f"リモートの履歴を書き換える push なので、利用者に確かめる(当たった引数: {arg})。")

    def test_ふつうのpushとブランチを消すpushは何も出さない(self):
        for tool in ("Bash", "PowerShell"):
            for command in ("git push -u origin x", "git push origin main:main",
                            "git push origin --delete x", "git push -d origin x", "git push origin :x"):
                with self.subTest(tool=tool, command=command):
                    self.assertIsNone(run(tool, {"command": command}))

    def test_当たらない例は何も出さない(self):
        cases = [
            ("Bash", {"command": "rm x"}),
            ("Bash", {"command": "git status"}),
            ("Bash", {"command": "echo 'rm -r x'"}),
            ("PowerShell", {"command": "Remove-Item x"}),
            ("Edit", {"file_path": "/work/repo/README.md"}),
            ("Read", {"file_path": "/work/repo/.claude/settings.json"}),
        ]
        for tool, tool_input in cases:
            with self.subTest(tool=tool, tool_input=tool_input):
                self.assertIsNone(run(tool, tool_input))

    def test_入力がJSONとして読めなければ何もしない(self):
        code, out, _ = helpers.run_main(hook.main, b"not json")
        self.assertEqual((code, out), (0, ""))


if __name__ == "__main__":
    unittest.main()
