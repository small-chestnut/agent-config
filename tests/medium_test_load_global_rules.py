"""claude/hooks/load_global_rules.py が、セッションの始めに全体の CLAUDE.md を渡すテスト。

仕様は docs/specs/load_global_rules.py.md。(ADR 0190-2・0216-3)
一時フォルダの rules/ を読むので medium。字数の上限は medium_test_global_claude_md_length が確かめる。
実行(この階層で): python -m unittest tests/medium_test_load_global_rules.py
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

hook = helpers.load_hook("load_global_rules")
CLAUDE_MD = "# 全体の規約\n\n- 行1\n"
WINDOWS_MD = "## Windows\n\n- 行2\n"


class 全体のCLAUDE_mdを渡す(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.rules = Path(temp.name) / "rules"
        self.rules.mkdir()
        (self.rules / "windows.md").write_text(WINDOWS_MD, encoding="utf-8")

    def put_claude_md(self):
        (self.rules / "CLAUDE.md").write_text(CLAUDE_MD, encoding="utf-8")

    def message(self, source, platform="linux"):
        return hook.rules_message({"source": source}, self.rules, platform)

    def test_起動と_clear_と圧縮の後にCLAUDE_mdを渡す(self):
        self.put_claude_md()
        for source in ("startup", "clear", "compact"):
            with self.subTest(source=source):
                self.assertEqual(self.message(source), "# 全体の規約\n\n- 行1")

    def test_Windowsのときだけwindows_mdを空行を1つ挟んで続ける(self):
        self.put_claude_md()
        self.assertEqual(self.message("startup", "win32"), "# 全体の規約\n\n- 行1\n\n## Windows\n\n- 行2")
        self.assertNotIn("Windows", self.message("startup", "darwin"))

    def test_再開とforkでは何も渡さない(self):
        self.put_claude_md()
        for source in ("resume", "fork", None):
            with self.subTest(source=source):
                self.assertIsNone(self.message(source))

    def test_CLAUDE_mdが無ければ何も渡さない(self):
        self.assertIsNone(self.message("startup", "win32"))

    def test_フックの隣のプラグインのrulesを読み_標準出力にSessionStartの追加の文脈のJSONを書き終了コード0(self):
        self.put_claude_md()
        plugin = self.rules.parent
        shutil.copytree(helpers.HOOKS, plugin / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
        result = helpers.run_script(plugin / "hooks" / "load_global_rules.py", event={"source": "startup"})
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        output = json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]
        self.assertEqual(output["hookEventName"], "SessionStart")
        self.assertTrue(output["additionalContext"].startswith("# 全体の規約"))

    def test_圧縮の後だけ_新しい版のCLAUDE_mdを渡し_起動では動いている版を渡す(self):
        self.put_claude_md()
        root = self.rules.parent
        running, new = root / "versions" / "running", root / "versions" / "new"
        shutil.copytree(helpers.HOOKS, running / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
        shutil.copytree(self.rules, running / "rules")
        (new / "rules").mkdir(parents=True)
        (new / "rules" / "CLAUDE.md").write_text("# 新しい規約\n", encoding="utf-8")
        (root / "plugins").mkdir()
        (root / "plugins" / "installed_plugins.json").write_text(json.dumps({"plugins": {"agent-config@agent-config": [
            {"installPath": str(running), "lastUpdated": "2026-12-31T00:00:00.000Z"},
            {"installPath": str(new), "lastUpdated": "2027-01-01T00:00:00.000Z"}]}}), encoding="utf-8")
        for source, start in (("compact", "# 新しい規約"), ("startup", "# 全体の規約"), ("clear", "# 全体の規約")):
            with self.subTest(source=source):
                result = helpers.run_script(running / "hooks" / "load_global_rules.py", event={"source": source},
                                            env=dict(os.environ, CLAUDE_CONFIG_DIR=str(root)))
                context = json.loads(result.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"]
                self.assertTrue(context.startswith(start), context)

    def test_標準入力が読めなくても何も出さずに終了コード0(self):
        code, out, _ = helpers.run_main(hook.main, b"not json")
        self.assertEqual((code, out), (0, ""))


if __name__ == "__main__":
    unittest.main()
