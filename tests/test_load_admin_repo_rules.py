"""claude/hooks/load_admin_repo_rules.py が、利用者が管理者相当のリポジトリでだけ、規則のファイルを読ませるテスト。

仕様は docs/specs/load_admin_repo_rules.py.md。(ADR 0189-2・0216-3)
フックの main() を同じプロセスの中で呼び、git と gh は run_command を差し替えるので、small。
実行(この階層で): python -m unittest discover -s tests
"""
import json
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

lar = helpers.load_hook("load_admin_repo_rules")
RULES_TEXT = (helpers.HOOKS / "admin_repo_rules.md").read_text(encoding="utf-8").strip()
PLUGIN_ROOT = helpers.HOOKS.parent.as_posix()
# フックが渡す文は、${CLAUDE_PLUGIN_ROOT} をプラグインの根のパスに置き換えたもの
RULES = RULES_TEXT.replace("${CLAUDE_PLUGIN_ROOT}", PLUGIN_ROOT)


def fake_commands(remotes: dict[str, str], admin: dict[str, object] | None = None,
                  in_repo: bool = True, gh_installed: bool = True):
    """git と gh の代わりの関数を返す。remotes は {リモートの名前: URL}、admin は {"持ち主/名前": permissions.admin の値}。
    admin に無いリポジトリは、gh が失敗する(見つからない)。"""
    admin = admin or {}

    def run_command(args, timeout):
        if args[0] == "git":
            if not in_repo:
                return subprocess.CompletedProcess(args, 128, "", "fatal: not a git repository")
            if "get-url" in args:
                return subprocess.CompletedProcess(args, 0, remotes[args[-1]] + "\n", "")
            if "remote" in args:
                return subprocess.CompletedProcess(args, 0, "".join(f"{name}\n" for name in remotes), "")
            return subprocess.CompletedProcess(args, 0, "true\n", "")
        if not gh_installed:
            raise FileNotFoundError("gh")
        repo = args[-1].removeprefix("repos/")
        if repo not in admin:
            return subprocess.CompletedProcess(args, 1, "", "gh: Not Found (HTTP 404)")
        return subprocess.CompletedProcess(
            args, 0, json.dumps({"permissions": {"admin": admin[repo], "push": True}}), "")

    return run_command


def run_hook(run_command, event=None):
    """フックを走らせ、標準出力を返す。run_command を差し替え、終了コードは 0 であることを確かめる。"""
    stdin = json.dumps(event if event is not None else {"cwd": "/work/repo"}).encode("utf-8")
    with mock.patch.object(lar, "run_command", run_command):
        code, out, _ = helpers.run_main(lar.main, stdin)
    assert code == 0
    return out


def context_of(out: str) -> str:
    """フックの標準出力から SessionStart の追加の文脈を取り出す。"""
    output = json.loads(out)["hookSpecificOutput"]
    assert output["hookEventName"] == "SessionStart"
    return output["additionalContext"]


class 管理者相当のリポジトリ(unittest.TestCase):
    def test_リモートが無ければ規則のファイルの中身を出す(self):
        out = run_hook(fake_commands({}))
        self.assertEqual(context_of(out), RULES)

    def test_全部のリモートで管理者なら規則のファイルの中身を出す(self):
        for remotes in ({"origin": "https://github.com/me/app.git"},
                        {"origin": "git@github.com:me/app.git"},
                        {"origin": "ssh://git@github.com/me/app"},
                        {"origin": "https://github.com/me/app.git", "backup": "git@github.com:me/other.git"}):
            with self.subTest(remotes=remotes):
                admin = {"me/app": True, "me/other": True}
                self.assertEqual(context_of(run_hook(fake_commands(remotes, admin))), RULES)

    def test_渡す文の_CLAUDE_PLUGIN_ROOT_はプラグインの根のパスに置き換わる(self):
        self.assertIn("${CLAUDE_PLUGIN_ROOT}", RULES_TEXT)
        context = context_of(run_hook(fake_commands({})))
        self.assertNotIn("CLAUDE_PLUGIN_ROOT", context)
        self.assertIn(f"python {PLUGIN_ROOT}/skills/task-team-se/task_git.py", context)

    def test_圧縮の後は_新しい版の規則とパスを渡す(self):
        new = Path("/versions/new")
        texts = {new / "hooks" / "admin_repo_rules.md": "新しい規則 ${CLAUDE_PLUGIN_ROOT}/x\n"}
        with (mock.patch.object(lar, "latest_plugin_root", lambda root: new),
              mock.patch.object(Path, "read_text", lambda path, **_: texts.get(path, RULES_TEXT))):
            for source, expected in (("compact", "新しい規則 /versions/new/x"), ("startup", RULES),
                                     ("resume", RULES), ("clear", RULES)):
                with self.subTest(source=source):
                    out = run_hook(fake_commands({}), {"cwd": "/work/repo", "source": source})
                    self.assertEqual(context_of(out), expected)

    def test_規則のファイルは管理者相当のときの文で始まる(self):
        self.assertTrue(RULES_TEXT.startswith("このリポジトリでは、利用者が管理者相当。"
                                         "次の規則は、全体の CLAUDE.md と skill の同じ所より先にする。"))


class 管理者相当でないリポジトリ(unittest.TestCase):
    def assert_nothing(self, run_command, event=None):
        self.assertEqual(run_hook(run_command, event), "")

    def test_リモートの管理者がfalseなら何も出さない(self):
        self.assert_nothing(fake_commands({"origin": "https://github.com/me/app.git"}, {"me/app": False}))

    def test_リモートの1つでも管理者がfalseなら何も出さない(self):
        remotes = {"origin": "https://github.com/me/app.git", "upstream": "https://github.com/org/app.git"}
        self.assert_nothing(fake_commands(remotes, {"me/app": True, "org/app": False}))

    def test_permissionsが無いか管理者がtrueでなければ何も出さない(self):
        for admin_value in (None, "true", 1, 0):
            with self.subTest(admin_value=admin_value):
                self.assert_nothing(fake_commands({"origin": "https://github.com/me/app.git"},
                                                  {"me/app": admin_value}))
        run_command = fake_commands({"origin": "https://github.com/me/app.git"})

        def no_permissions(args, timeout):
            return (subprocess.CompletedProcess(args, 0, "{}", "") if args[0] == "gh"
                    else run_command(args, timeout))

        self.assert_nothing(no_permissions)

    def test_GitHubでないリモートがあれば何も出さない(self):
        for remotes in ({"origin": "https://gitlab.com/me/app.git"},
                        {"origin": "https://github.com/me/app.git", "other": "git@gitlab.com:me/app.git"},
                        {"origin": "/srv/git/app.git"},
                        {"origin": "https://github.com/me"}):
            with self.subTest(remotes=remotes):
                self.assert_nothing(fake_commands(remotes, {"me/app": True}))

    def test_ghが失敗するか無いか返らなければ何も出さない(self):
        remotes = {"origin": "https://github.com/me/app.git"}
        self.assert_nothing(fake_commands(remotes, {}))
        self.assert_nothing(fake_commands(remotes, {"me/app": True}, gh_installed=False))
        run_command = fake_commands(remotes, {"me/app": True})

        def times_out(args, timeout):
            if args[0] == "gh":
                raise subprocess.TimeoutExpired(args, timeout)
            return run_command(args, timeout)

        self.assert_nothing(times_out)

    def test_ghが管理者でないJSONでない答えを返しても何も出さない(self):
        remotes = {"origin": "https://github.com/me/app.git"}
        run_command = fake_commands(remotes, {"me/app": True})
        for text in ("not json", "[]", "null"):
            with self.subTest(text=text):
                self.assert_nothing(lambda args, timeout, text=text: (
                    subprocess.CompletedProcess(args, 0, text, "") if args[0] == "gh"
                    else run_command(args, timeout)))

    def test_gitのリポジトリでなければ何も出さない(self):
        self.assert_nothing(fake_commands({}, in_repo=False))

    def test_標準入力が読めなくても何も出さずに終わる(self):
        # cwd が無ければ今のフォルダを使う。git が失敗する環境(リポジトリでない)として扱う
        with mock.patch.object(lar, "run_command", fake_commands({}, in_repo=False)):
            code, out, _ = helpers.run_main(lar.main, b"not json")
        self.assertEqual((code, out), (0, ""))


class コマンドの呼び方(unittest.TestCase):
    def test_gitはイベントのcwdで動かし_ghは管理者の権限を持つpermissionsだけ読む(self):
        calls = []
        base = fake_commands({"origin": "https://github.com/me/app.git"}, {"me/app": True})

        def recording(args, timeout):
            calls.append((args, timeout))
            return base(args, timeout)

        run_hook(recording, {"cwd": "/work/repo"})
        git_calls = [args for args, _ in calls if args[0] == "git"]
        self.assertTrue(git_calls)
        for args in git_calls:
            self.assertEqual(args[1:3], ["-C", "/work/repo"])
        gh_calls = [args for args, _ in calls if args[0] == "gh"]
        self.assertEqual(gh_calls, [["gh", "api", "repos/me/app"]])
        self.assertTrue(all(0 < timeout <= 10 for _, timeout in calls))


if __name__ == "__main__":
    unittest.main()
