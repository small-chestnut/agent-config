"""claude/hooks/drop_closed_tasks_from_pl_summary.py が、PL の会話の圧縮の前に、終わったタスクを残さない指示を書くテスト。

仕様は docs/specs/drop_closed_tasks_from_pl_summary.py.md。(ADR 0216-1)
一時フォルダに記録を置き、フックを別のプロセスで走らせるので medium。
実行(この階層で): python -m unittest tests/medium_test_drop_closed_tasks_from_pl_summary.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

SCRIPT = helpers.HOOKS / "drop_closed_tasks_from_pl_summary.py"


class PLの要約への指示(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.record = Path(temp.name) / "record.jsonl"

    def run_hook(self, *skills):
        self.record.write_text("".join(json.dumps({"message": {"content": [
            {"type": "tool_use", "name": "Skill", "input": {"skill": skill}}]}}) + "\n" for skill in skills),
            encoding="utf-8")
        result = helpers.run_script(SCRIPT, timeout=30, event={
            "hook_event_name": "PreCompact", "trigger": "auto", "transcript_path": str(self.record)})
        self.assertEqual((result.returncode, result.stderr), (0, b""))
        return result.stdout.decode("utf-8")

    def test_PLのskillを最後に呼んだ会話の圧縮の前に_終わったタスクを残さない指示を書く(self):
        for skills in (["task-team-lead"], ["task-team-se", "agent-config:task-team-lead", "write-spec"]):
            with self.subTest(skills=skills):
                out = self.run_hook(*skills)
                self.assertTrue(out.startswith("この会話は、複数のタスクのチームをまとめる PL の会話で、"), out)
                self.assertIn("\n- 終わって報告まで済んだタスクは、要約のどの節にも書かない。", out)

    def test_SEのskillを最後に呼んだ会話と_役割のskillを呼んでいない会話では何も書かない(self):
        for skills in (["task-team-lead", "task-team-se"], ["write-spec"], []):
            with self.subTest(skills=skills):
                self.assertEqual(self.run_hook(*skills), "")


if __name__ == "__main__":
    unittest.main()
