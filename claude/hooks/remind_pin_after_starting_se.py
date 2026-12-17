"""SE のセッションを開始した直後に、ピン留めするよう Claude に通知する(Claude Code の PostToolUse フック。ADR 0071-1・0057-2)。

tool_name が mcp__ccd_session__start_session で、tool_input.name が -se で終わるときだけ、
「開始した SE を、`set_pinned` でピン留めする。(ADR 0057-2)」を additionalContext で通知し、exit 0 で終わる。
"""
import sys

from hook_event import read_event, write_post_tool_use_context

START_SESSION = "mcp__ccd_session__start_session"
MESSAGE = "開始した SE を、`set_pinned` でピン留めする。(ADR 0057-2)"


def pin_message(event: dict) -> str | None:
    """通知するメッセージ。何もしないときは None。"""
    if event.get("tool_name") != START_SESSION:
        return None
    name = (event.get("tool_input") or {}).get("name")
    if isinstance(name, str) and name.endswith("-se"):
        return MESSAGE
    return None


def main() -> int:
    event = read_event()
    if event is None:
        return 0
    message = pin_message(event)
    if message is None:
        return 0
    write_post_tool_use_context(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
