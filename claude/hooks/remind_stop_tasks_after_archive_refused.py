"""動いている作業を理由にアーカイブを断られた直後に、残ったバックグラウンドタスクを止めさせるよう Claude に通知する(Claude Code の PostToolUseFailure フック。ADR 0149-1)。

tool_name が mcp__ccd_session_mgmt__archive_session で、error に `still has live work` があるときだけ、
「タスクを終えたチームの子セッションなら、その子セッションに、残ったバックグラウンドタスクを止めるよう `SendMessage` で頼み、
そのターンが終わってから `archive_session` で閉じ直す。(ADR 0149-1)」を additionalContext で通知し、exit 0 で終わる。
"""
import sys

from hook_event import read_event, write_additional_context

ARCHIVE_SESSION = "mcp__ccd_session_mgmt__archive_session"
LIVE_WORK = "still has live work"
MESSAGE = ("タスクを終えたチームの子セッションなら、その子セッションに、残ったバックグラウンドタスクを止めるよう "
           "`SendMessage` で頼み、そのターンが終わってから `archive_session` で閉じ直す。(ADR 0149-1)")


def stop_tasks_message(event: dict) -> str | None:
    """通知するメッセージ。何もしないときは None。"""
    if event.get("tool_name") != ARCHIVE_SESSION:
        return None
    error = event.get("error")
    if isinstance(error, str) and LIVE_WORK in error:
        return MESSAGE
    return None


def main() -> int:
    event = read_event()
    if event is None:
        return 0
    message = stop_tasks_message(event)
    if message is None:
        return 0
    write_additional_context("PostToolUseFailure", message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
