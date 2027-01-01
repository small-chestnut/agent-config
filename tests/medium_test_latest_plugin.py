"""claude/hooks/latest_plugin.py が、インストールされている最新の版のプラグインの根を選ぶテスト。

仕様は docs/specs/plugin.md の「最新の版」の行。(ADR 0216-3)
一時フォルダに installed_plugins.json と版のフォルダを置くので medium。
実行(この階層で): python -m unittest tests/medium_test_latest_plugin.py
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

hook = helpers.load_hook("latest_plugin")


class 最新の版を選ぶ(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.config = Path(temp.name).resolve()
        self.cache = self.config / "plugins" / "cache" / "agent-config" / "agent-config"
        self.running = self.make_version(self.cache / "running")
        env = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(self.config)})
        env.start()
        self.addCleanup(env.stop)

    def make_version(self, folder):
        folder.mkdir(parents=True)
        return folder

    def put_installed(self, text):
        (self.config / "plugins" / "installed_plugins.json").write_text(text, encoding="utf-8")

    def test_同じ親フォルダの版のうち_最も新しく更新されたものを選ぶ(self):
        newest = self.make_version(self.cache / "newest")
        older = self.make_version(self.cache / "older")
        other = self.make_version(self.config / "plugins" / "cache" / "other" / "other" / "v1")

        def item(folder, updated):
            return {"installPath": str(folder), "lastUpdated": updated}

        self.put_installed(json.dumps({"version": 2, "plugins": {
            "agent-config@agent-config": [
                item(self.running, "2026-12-30T00:00:00.000Z"),
                item(newest, "2027-01-01T08:00:00.000Z"),
                item(older, "2026-12-31T00:00:00.000Z"),
                item(self.cache / "deleted", "2027-01-02T00:00:00.000Z")],
            "other@other": [item(other, "2027-01-03T00:00:00.000Z")]}}))
        self.assertEqual(hook.latest_plugin_root(self.running), newest)

    def test_installed_plugins_jsonが無い_読めない_形が違うときは_動いている版のまま(self):
        self.assertEqual(hook.latest_plugin_root(self.running), self.running)
        newer = str(self.make_version(self.cache / "newer"))
        for content in ("not json", "[]", "{}", '{"plugins": []}', '{"plugins": {"a": null}}',
                        '{"plugins": {"a": ["x", {}]}}',
                        json.dumps({"plugins": {"a": [{"installPath": 1, "lastUpdated": "2027-01-01T00:00:00.000Z"},
                                                      {"installPath": newer, "lastUpdated": 1},
                                                      {"installPath": newer}]}})):
            with self.subTest(content=content):
                self.put_installed(content)
                self.assertEqual(hook.latest_plugin_root(self.running), self.running)


if __name__ == "__main__":
    unittest.main()
