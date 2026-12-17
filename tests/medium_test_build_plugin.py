"""scripts/build_plugin.py が、claude/ の下からプラグインを作るテスト。

仕様は docs/specs/build_plugin.py.md。(ADR 0190-1・0190-6)
一時フォルダに小さな claude/ を持つリポジトリを作り、スクリプトを別のプロセスで走らせるので、medium。
実行(この階層で): python -m unittest tests/medium_test_build_plugin.py
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

SCRIPT = helpers.ROOT / "scripts" / "build_plugin.py"
DOC = "# 見出し\n\n- 規則の行。(ADR 0006-1)\n- もう1つの行。(ADR 0097-2・0111-1)\n"
STRIPPED_DOC = "# 見出し\n\n- 規則の行。\n- もう1つの行。\n"


class プラグインを作る(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "repo"
        self.out = Path(temp.name) / "out"
        self.files = {
            "claude/.claude-plugin/plugin.json": '{"name": "p"}\n',
            "claude/rules/CLAUDE.md": DOC,
            "claude/skills/s/SKILL.md": DOC,
            "claude/hooks/h.py": "# (ADR 0006-1) はそのまま\n",
            "claude/hooks/hooks.json": '{"note": "(ADR 0006-1)"}\n',
        }
        for rel, text in self.files.items():
            self.write(self.root / rel, text)

    def write(self, path: Path, text: str) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(text.encode("utf-8"))

    def build(self, *args: str):
        """リポジトリの scripts/ に build_plugin.py を置いて走らせる(ROOT をこのリポジトリにするため)。"""
        script = self.root / "scripts" / "build_plugin.py"
        self.write(script, SCRIPT.read_text(encoding="utf-8"))
        return helpers.run_script(script, str(self.out), *args)

    def read(self, rel: str) -> str:
        return (self.out / "plugin" / rel).read_bytes().decode("utf-8")

    def test_claudeの下の全部のファイルを同じ相対パスで写す(self):
        result = self.build()
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        written = {p.relative_to(self.out / "plugin").as_posix()
                   for p in (self.out / "plugin").rglob("*") if p.is_file()}
        self.assertEqual(written, {rel.removeprefix("claude/") for rel in self.files})

    def test_mdはADRの番号の括弧を消し_ほかのファイルはそのまま写す(self):
        self.build()
        self.assertEqual(self.read("rules/CLAUDE.md"), STRIPPED_DOC)
        self.assertEqual(self.read("skills/s/SKILL.md"), STRIPPED_DOC)
        self.assertEqual(self.read("hooks/h.py"), self.files["claude/hooks/h.py"])
        self.assertEqual(self.read("hooks/hooks.json"), self.files["claude/hooks/hooks.json"])

    def test_pycacheの下は写さない(self):
        self.write(self.root / "claude" / "hooks" / "__pycache__" / "h.pyc", "x")
        self.build()
        self.assertFalse((self.out / "plugin" / "hooks" / "__pycache__").exists())

    def test_前からあるプラグインのファイルは消して作り直し_出力先のほかには触らない(self):
        self.write(self.out / "plugin" / "old.md", "古い")
        self.write(self.out / "keep.txt", "残す")
        self.build()
        self.assertFalse((self.out / "plugin" / "old.md").exists())
        self.assertEqual((self.out / "keep.txt").read_text(encoding="utf-8"), "残す")

    def test_plugin_jsonが無ければ何も写さずに理由を出して終了コード1(self):
        (self.root / "claude" / ".claude-plugin" / "plugin.json").unlink()
        result = self.build()
        self.assertEqual(result.returncode, 1)
        self.assertIn("plugin.json", result.stderr.decode("utf-8", "replace"))
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
