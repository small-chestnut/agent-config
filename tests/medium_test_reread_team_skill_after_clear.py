"""claude/hooks/reread_team_skill_after_clear.py が、会話を消す前の役割を残し、話しかけられたら役割の skill を読むよう渡すテスト。

仕様は docs/specs/reread_team_skill_after_clear.py.md。(ADR 0172-2)

実行(この階層で): python -m unittest tests/medium_test_reread_team_skill_after_clear.py
"""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

SCRIPT = helpers.HOOKS / "reread_team_skill_after_clear.py"
SESSION_ID = "local_0a1b2c3d-4e5f"
MESSAGE = ("このセッションは、会話を消す前に skill `task-team-lead` の役割だった。"
           "ほかのことより先に、skill `task-team-lead` を Skill ツールで読む。")


class 会話を消した役割のセッションに役割のskillを読ませる(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.config = self.root / "config"
        self.role_file = self.config / "team-roles" / SESSION_ID

    def record(self, *skills: str) -> Path:
        """Skill ツールで skills を順に呼んだ会話の記録を作る。"""
        rows = [{"message": {"content": [{"type": "text", "text": "こんにちは"}]}}]
        rows += [{"message": {"content": [{"type": "tool_use", "name": "Skill", "input": {"skill": skill}}]}}
                 for skill in skills]
        path = self.root / "record.jsonl"
        path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")
        return path

    def run_hook(self, event: dict, session_id: str | None = SESSION_ID) -> str:
        env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.config))
        env.pop("CLAUDE_CODE_HOST_SESSION_ID", None)
        if session_id is not None:
            env["CLAUDE_CODE_HOST_SESSION_ID"] = session_id
        result = helpers.run_script(SCRIPT, event=event, env=env)
        self.assertEqual((0, b""), (result.returncode, result.stderr))
        return result.stdout.decode("utf-8")

    def clear(self, record: Path, target: str = "self", **kwargs) -> str:
        return self.run_hook({"hook_event_name": "PostToolUse", "tool_name": "mcp__ccd_session_mgmt__clear_session",
                              "tool_input": {"session_id": target}, "transcript_path": str(record)}, **kwargs)

    def submit(self, record: Path, **kwargs) -> str:
        return self.run_hook({"hook_event_name": "UserPromptSubmit", "prompt": "今どう?",
                              "transcript_path": str(record)}, **kwargs)

    def keep_role(self, text: str = "task-team-lead\n") -> None:
        self.role_file.parent.mkdir(parents=True, exist_ok=True)
        self.role_file.write_text(text, encoding="utf-8")

    def assert_message(self, stdout: str) -> None:
        self.assertEqual({"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": MESSAGE}},
                         json.loads(stdout))

    def test_自分の会話を消すと最後に読んだ役割を残す(self):
        self.assertEqual("", self.clear(self.record("task-team-se", "task-team-lead", "write-spec")))
        self.assertEqual(["task-team-lead"], self.role_file.read_text(encoding="utf-8").splitlines())
        self.clear(self.record("task-team-qa"))
        self.assertEqual(["task-team-qa"], self.role_file.read_text(encoding="utf-8").splitlines())

    def test_プラグインの名前を付けたskillを読んでいた会話を消すと_付けない形の名前を残す(self):
        self.clear(self.record("agent-config:task-team-se"))
        self.assertEqual(self.role_file.read_text(encoding="utf-8"), "task-team-se\n")

    def test_ほかのセッションを消しても役割を残さない(self):
        self.clear(self.record("task-team-lead"), target="local_ffffffff")
        self.assertFalse(self.role_file.exists())

    def test_役割のskillを読んでいない会話を消しても役割を残さない(self):
        for record in (self.record("write-spec", "task-team"), self.root / "no-record.jsonl"):
            with self.subTest(record=record.name):
                self.clear(record)
                self.assertFalse(self.role_file.exists())

    def test_消した後に話しかけると役割のskillを読むよう渡す(self):
        self.clear(self.record("task-team-lead"))
        self.assert_message(self.submit(self.record()))

    def test_消した後に会話の記録のファイルがまだ無くても役割のskillを読むよう渡す(self):
        self.keep_role()
        self.assert_message(self.submit(self.root / "no-record.jsonl"))

    def test_役割のskillを読み直した後は渡さない(self):
        self.keep_role()
        self.assertEqual("", self.submit(self.record("task-team-lead")))

    def test_役割を残していないセッションには渡さない(self):
        self.assertEqual("", self.submit(self.record()))
        for text in ("write-spec\n", ""):
            with self.subTest(text=text):
                self.keep_role(text)
                self.assertEqual("", self.submit(self.record()))

    def test_アプリのセッションのidが無いか使えない文字を含めば何もしない(self):
        for session_id in (None, "", "../outside", "a b", "セッション"):
            with self.subTest(session_id=session_id):
                self.clear(self.record("task-team-lead"), session_id=session_id)
                self.assertEqual([], [p for p in self.root.rglob("*") if p.is_file() and p.name != "record.jsonl"])
                self.assertEqual("", self.submit(self.record(), session_id=session_id))


if __name__ == "__main__":
    unittest.main()
