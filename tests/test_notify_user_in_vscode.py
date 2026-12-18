"""claude/hooks/notify_user_in_vscode.py が、VS Code の会話の画面のセッションが利用者を待つときに、通知を出すかと本文を決めるテスト。

仕様は docs/specs/notify_user_in_vscode.py.md。
入力の dict と環境変数の値と「前面が VS Code か」を関数に渡すだけで、OS には触れないので、1つのプロセスのメモリだけで終わる small。
実行(この階層で): python -m unittest discover -s tests
"""
import sys
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

hook = helpers.load_hook("notify_user_in_vscode")

VSCODE = "claude-vscode"
CWD = "C:\\Users\\Reo\\dev\\projects\\agent-config"
SESSION = "11111111-2222-3333-4444-555555555555"

PERMISSION = {"hook_event_name": "Notification", "notification_type": "permission_prompt",
              "cwd": CWD, "session_id": SESSION}
QUESTION = {"hook_event_name": "PreToolUse", "tool_name": "AskUserQuestion",
            "cwd": CWD, "session_id": SESSION}
STOP = {"hook_event_name": "Stop", "cwd": CWD, "session_id": SESSION}


def decide(event, entrypoint=VSCODE, foreground_is_vscode=False):
    return hook.toast_text(event, entrypoint, foreground_is_vscode)


class VSCodeで利用者を待つセッションの通知(unittest.TestCase):
    def test_VS_Codeの会話の画面で許可を求めたら許可を待つ本文を返す(self):
        self.assertEqual(decide(PERMISSION), ("agent-config", "ツールの使用の許可を待っています"))

    def test_バックグラウンドのセッションでは許可を求めても質問しても通知しない(self):
        for event in (PERMISSION, QUESTION):
            with self.subTest(event=event["hook_event_name"]):
                self.assertIsNone(decide(event, entrypoint="cli"))

    def test_選択肢で質問したら回答を待つ本文を返す(self):
        self.assertEqual(decide(QUESTION), ("agent-config", "質問への回答を待っています"))

    def test_VS_Codeの会話の画面で返答を終えたら入力を待つ本文を返す(self):
        for event in (STOP, {**STOP, "background_tasks": []}):
            with self.subTest(event=event):
                self.assertEqual(decide(event), ("agent-config", "返答を終えて、入力を待っています"))

    def test_バックグラウンドのセッションが返答を終えても通知しない(self):
        self.assertIsNone(decide(STOP, entrypoint="cli"))

    def test_CLAUDE_CODE_ENTRYPOINTが無いかほかの値なら通知しない(self):
        for entrypoint in (None, "", "sdk-py", "claude-vscode-x"):
            with self.subTest(entrypoint=entrypoint):
                self.assertIsNone(decide(PERMISSION, entrypoint=entrypoint))

    def test_バックグラウンドの作業を待って止まったときは通知しない(self):
        event = {**STOP, "background_tasks": [{"id": "b1", "type": "bash"}]}
        self.assertIsNone(decide(event))

    def test_デスクトップアプリのセッションでは通知しない(self):
        for event in (PERMISSION, QUESTION, STOP):
            with self.subTest(event=event["hook_event_name"]):
                self.assertIsNone(decide(event, entrypoint="claude-desktop"))

    def test_前面がVS_Codeなら通知しない(self):
        for event in (PERMISSION, QUESTION, STOP):
            with self.subTest(event=event["hook_event_name"]):
                self.assertIsNone(decide(event, foreground_is_vscode=True))

    def test_許可を求めるほかのNotificationでは通知しない(self):
        for kind in ("idle_prompt", "auth_success", "elicitation_dialog", None):
            with self.subTest(kind=kind):
                self.assertIsNone(decide({**PERMISSION, "notification_type": kind}))

    def test_通知のXMLは見出しと本文を逃がし押すとそのセッションの会話を開く(self):
        xml = hook.toast_xml("a<b>&\"c'", "x & y", SESSION)
        toast = ET.fromstring(xml)
        self.assertEqual(toast.get("activationType"), "protocol")
        self.assertEqual(toast.get("launch"), f"vscode://anthropic.claude-code/open?session={SESSION}")
        self.assertEqual([t.text for t in toast.iter("text")], ["a<b>&\"c'", "x & y"])
        script = hook.toast_script("it's", "body", SESSION)
        self.assertIn("it''s", script)


if __name__ == "__main__":
    unittest.main()
