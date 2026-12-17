"""フックが Claude Code とやり取りする所(標準入力の JSON を読む・追加の文脈を書く)。フックが import して使う。"""
import json
import sys


def read_event() -> dict | None:
    """標準入力を UTF-8 の JSON のオブジェクトとして読む。読めないか、オブジェクトでなければ None。"""
    try:
        event = json.loads(sys.stdin.buffer.read().decode("utf-8"))
    except (OSError, ValueError):
        return None
    return event if isinstance(event, dict) else None


def write_additional_context(hook_event_name: str, message: str) -> None:
    """message を、hook_event_name のイベントの追加の文脈(hookSpecificOutput の additionalContext)の JSON で標準出力に書く。"""
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps({"hookSpecificOutput": {"hookEventName": hook_event_name,
                                             "additionalContext": message}}, ensure_ascii=False))


def write_post_tool_use_context(message: str) -> None:
    """message を、PostToolUse の追加の文脈の JSON で標準出力に書く。"""
    write_additional_context("PostToolUse", message)
