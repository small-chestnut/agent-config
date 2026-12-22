"""配るプラグインの形(plugin.json・marketplace.json・hooks.json・全体の CLAUDE.md の置き場)が、仕様のとおりであることを確かめるテスト。

仕様は docs/specs/plugin.md。(ADR 0190-1・0190-2)
リポジトリのファイルを読むので medium。
実行(この階層で): python -m unittest tests/medium_test_plugin_layout.py
"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

ROOT = helpers.ROOT
PLUGIN = ROOT / "claude"
HOOK_FILE = re.compile(r"\$\{CLAUDE_PLUGIN_ROOT\}/hooks/([\w.-]+)")


def read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def hook_commands() -> list[str]:
    registered = read_json(PLUGIN / "hooks" / "hooks.json")["hooks"]
    return [hook["command"] for groups in registered.values() for group in groups for hook in group["hooks"]]


class プラグインの形(unittest.TestCase):
    def test_plugin_jsonとmarketplace_jsonの名前はagent_config(self):
        plugin = read_json(PLUGIN / ".claude-plugin" / "plugin.json")
        marketplace = read_json(ROOT / ".claude-plugin" / "marketplace.json")
        self.assertEqual(plugin["name"], "agent-config")
        self.assertEqual(marketplace["name"], "agent-config")
        self.assertEqual([p["name"] for p in marketplace["plugins"]], ["agent-config"])

    def test_plugin_jsonにversionを書かない(self):
        self.assertNotIn("version", read_json(PLUGIN / ".claude-plugin" / "plugin.json"))

    def test_marketplaceのソースはこのリポジトリのブランチpluginの根(self):
        source = read_json(ROOT / ".claude-plugin" / "marketplace.json")["plugins"][0]["source"]
        self.assertEqual((source["source"], source["ref"]), ("github", "plugin"))

    def test_hooks_jsonの全部のコマンドは_claude_hooksにあるファイルを指す(self):
        commands = hook_commands()
        self.assertTrue(commands)
        for command in commands:
            with self.subTest(command=command):
                match = HOOK_FILE.search(command)
                self.assertIsNotNone(match, "コマンドが ${CLAUDE_PLUGIN_ROOT}/hooks/<ファイル> を指していない")
                self.assertTrue((PLUGIN / "hooks" / match[1]).is_file())

    def test_hooks_jsonの全部のmoduleは_claude_hooksにあるファイルを指す(self):
        modules = read_json(PLUGIN / "hooks" / "hooks.json").get("modules", [])
        self.assertTrue(modules)
        for module in modules:
            with self.subTest(module=module):
                path = (PLUGIN / "hooks" / module).resolve()
                self.assertEqual(path.parent, (PLUGIN / "hooks").resolve())
                self.assertTrue(path.is_file())

    def test_modの役割のeffortはskill_task_team_leadの開始の行と同じ(self):
        skill = (PLUGIN / "skills" / "task-team-lead" / "SKILL.md").read_text(encoding="utf-8")
        start = re.search(r"SE と QA は最新の Opus の (\w+)、PG は最新の Opus の (\w+) で開始し", skill)
        self.assertIsNotNone(start, "skill task-team-lead に開始の行が無い")
        mod = (PLUGIN / "hooks" / "keep_role_effort_in_vscode.ts").read_text(encoding="utf-8")
        efforts = dict(re.findall(r"'(task-team-[a-z]+)': '([a-z]+)'", mod))
        self.assertEqual(
            {role: efforts.get(f"task-team-{role}") for role in ("se", "qa", "pg")},
            {"se": start[1], "qa": start[1], "pg": start[2]},
        )

    def test_claudeの根にCLAUDE_mdを置かない(self):
        self.assertFalse((PLUGIN / "CLAUDE.md").exists())
        self.assertTrue((PLUGIN / "rules" / "CLAUDE.md").is_file())

    def test_セッションの始めに全体の規約と止める規則を読ませるフックを登録している(self):
        registered = read_json(PLUGIN / "hooks" / "hooks.json")["hooks"]
        self.assertIn("load_global_rules.py", registered["SessionStart"][0]["hooks"][0]["command"])
        self.assertIn("block_irreversible_operations.py", registered["PreToolUse"][0]["hooks"][0]["command"])


if __name__ == "__main__":
    unittest.main()
