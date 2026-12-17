"""利用者の発言のたびに、会話のコンテキストの使用量を Claude に伝えるフック(UserPromptSubmit。ADR 0187-3)。

仕様は docs/specs/show_context_usage.py.md。
会話の記録(transcript_path)を1行ずつ JSON として読み、最後の使用量の入った応答(API の失敗や中断で書かれる応答は除く)の
input_tokens・cache_read_input_tokens・cache_creation_input_tokens の和を、万の単位で小数1桁にして追加の文脈で渡す。
記録が無いか、使用量の入った応答が無いときは何も書かない。どの場合も exit 0。
"""
import json
import sys

from hook_event import read_event, write_additional_context

SYNTHETIC_MODEL = "<synthetic>"  # API の失敗や中断で Claude Code が記録に書く応答のモデル名。使用量は 0
USAGE_KEYS = ("input_tokens", "cache_read_input_tokens", "cache_creation_input_tokens")


def usage_total(row) -> int | None:
    """記録の1行が使用量の入った応答なら、3つの使用量の和。そうでなければ None。"""
    message = row.get("message") if isinstance(row, dict) else None
    if not isinstance(message, dict) or message.get("model") == SYNTHETIC_MODEL:
        return None
    usage = message.get("usage")
    if not isinstance(usage, dict):
        return None
    values = [usage.get(key) for key in USAGE_KEYS]
    if not all(isinstance(v, int) and not isinstance(v, bool) for v in values):
        return None
    return sum(values)


def last_usage(record_path) -> int | None:
    """記録で、最後の使用量の入った応答の使用量の和。無いか、読めなければ None。"""
    total = None
    try:
        with open(record_path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                found = usage_total(row)
                total = total if found is None else found
    except (OSError, ValueError):
        return None
    return total


def usage_message(event: dict) -> str | None:
    """渡す文。何も渡さないときは None。"""
    total = last_usage(event.get("transcript_path") or "")
    if total is None:
        return None
    return f"コンテキストの使用量: {total / 10000:.1f}万トークン。(ADR 0187-3)"


def main() -> int:
    event = read_event()
    message = usage_message(event) if event is not None else None
    if message:
        write_additional_context("UserPromptSubmit", message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
