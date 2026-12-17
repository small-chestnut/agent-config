"""claude/hooks/remind_stop_tasks_after_archive_refused.py が、アーカイブを断られた後に、残ったバックグラウンドタスクを止めさせるよう知らせるテスト。

仕様は docs/specs/remind_stop_tasks_after_archive_refused.py.md。
失敗したツールの JSON を関数に渡して返りの文を見るだけで、外部にアクセスしないので small。
実行(この階層で): python -m unittest discover -s tests
"""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from helpers import load_hook

hook = load_hook("remind_stop_tasks_after_archive_refused")

ARCHIVE = "mcp__ccd_session_mgmt__archive_session"
LIVE_WORK = ("Session local_x (\"0148 SE\") was not archived: it still has live work (an agent run, "
             "a Remote Control client, a queued message or a background task). "
             "Wait or ask the user; they can also archive it from the sidebar.")
PINNED = "Session x was not archived because it is pinned."


def event(tool_name: str, error: str) -> dict:
    return {"hook_event_name": "PostToolUseFailure", "tool_name": tool_name,
            "tool_input": {"session_id": "local_x"}, "error": error}


class アーカイブを断られた後の通知(unittest.TestCase):
    def test_動いている作業を理由にアーカイブを断られた後に残ったバックグラウンドタスクを止めさせて閉じ直すよう知らせる(self):
        message = hook.stop_tasks_message(event(ARCHIVE, LIVE_WORK))
        self.assertEqual(message, "タスクを終えたチームの子セッションなら、その子セッションに、残ったバックグラウンドタスクを止めるよう "
                                  "`SendMessage` で頼み、そのターンが終わってから `archive_session` で閉じ直す。(ADR 0149-1)")

    def test_ほかの理由で失敗したアーカイブの後には知らせない(self):
        self.assertIsNone(hook.stop_tasks_message(event(ARCHIVE, PINNED)))

    def test_アーカイブでないツールが失敗した後には知らせない(self):
        self.assertIsNone(hook.stop_tasks_message(event("mcp__ccd_session_mgmt__clear_session", LIVE_WORK)))


if __name__ == "__main__":
    unittest.main()
