"""自分の会話を消した役割のセッションに話しかけたら、役割の skill を読むよう Claude に渡すフック。

PostToolUse(clear_session)で、消す前の役割の skill の名前をファイルに残し、UserPromptSubmit で読む。
仕様は docs/specs/reread_team_skill_after_clear.py.md。
"""
import os
import re
import sys
from pathlib import Path

from add_team_skill_to_team_roles import ROLE_SKILLS, config_dir
from hook_event import read_event, write_additional_context
from reinject_team_skills_after_compact import called_role

# アプリのセッションの id はファイル名にするので、フォルダの外を指せる文字を通さない
SESSION_ID = re.compile(r"[A-Za-z0-9_-]+")


def role_file() -> Path | None:
    """このセッションの役割を残すファイル。アプリのセッションの id が使えなければ None。"""
    session_id = os.environ.get("CLAUDE_CODE_HOST_SESSION_ID", "")
    return config_dir() / "team-roles" / session_id if SESSION_ID.fullmatch(session_id) else None


def keep_role(event: dict, path: Path) -> None:
    """自分の会話を消した直後なら、会話の記録で最後に呼んだ役割の skill の名前を path に残す。"""
    tool_input = event.get("tool_input")
    if (event.get("tool_name") != "mcp__ccd_session_mgmt__clear_session"
            or not isinstance(tool_input, dict) or tool_input.get("session_id") != "self"):
        return
    role = called_role(event.get("transcript_path") or "")
    if role:
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(role + "\n", encoding="utf-8")
        except OSError:
            return


def reread_message(event: dict, path: Path) -> str | None:
    """path に役割が残っていて、会話の記録で役割の skill をまだ呼んでいなければ、読むよう伝える文。"""
    try:
        role = path.read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None
    if role not in ROLE_SKILLS or called_role(event.get("transcript_path") or ""):
        return None
    return (f"このセッションは、会話を消す前に skill `{role}` の役割だった。"
            f"ほかのことより先に、skill `{role}` を Skill ツールで読む。")


def main() -> int:
    event = read_event()
    path = role_file()
    if event is None or path is None:
        return 0
    if event.get("hook_event_name") == "PostToolUse":
        keep_role(event, path)
    elif event.get("hook_event_name") == "UserPromptSubmit":
        message = reread_message(event, path)
        if message:
            write_additional_context("UserPromptSubmit", message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
