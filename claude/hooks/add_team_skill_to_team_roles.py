"""PL・SE・PG・QA の skill を読んだ直後に、skill task-team の本文を Claude に渡す(Claude Code の PostToolUse フック。ADR 0071-1・0083-1)。

tool_name が Skill で、tool_input.skill が task-team-lead・task-team-se・task-team-pg・task-team-qa のどれかのときだけ動く。
プラグインの skills/task-team/SKILL.md の、先頭の --- で囲んだ所を除き、${CLAUDE_PLUGIN_ROOT} をプラグインの根のパスに
置き換えた本文を、「skill `task-team` も読む。」の次の行から続けて additionalContext で通知し、exit 0 で終わる。
プラグインの名前を付けた skill の名前(agent-config:task-team-se)も同じに扱う。
そのファイルが無ければ何もしない。(ADR 0190-1)
"""
import os
import sys
from pathlib import Path

from hook_event import read_event, write_post_tool_use_context

ROLE_SKILLS = ("task-team-lead", "task-team-se", "task-team-pg", "task-team-qa")
TEAM = "task-team"
PLUGIN_NAME = "agent-config"
PLUGIN_ROOT = Path(__file__).resolve().parents[1]


def config_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def role_name(skill) -> str | None:
    """Skill ツールに渡された skill の名前が task-team の役割なら、プラグインの名前を付けない形の名前。"""
    if not isinstance(skill, str):
        return None
    name = skill.removeprefix(f"{PLUGIN_NAME}:")
    return name if name in ROLE_SKILLS else None


def skill_body(skills_dir: Path, name: str) -> str:
    """skills_dir の skill の SKILL.md の、先頭の --- で囲んだ所を除き、${CLAUDE_PLUGIN_ROOT} を置き換えた本文。
    プラグインの根は skills_dir の1つ上。読めなければ OSError。"""
    text = strip_front_matter((skills_dir / name / "SKILL.md").read_text(encoding="utf-8"))
    return text.replace("${CLAUDE_PLUGIN_ROOT}", skills_dir.parent.as_posix())


def strip_front_matter(text: str) -> str:
    """先頭の --- で囲んだ所を除く。"""
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        for i in range(1, len(lines)):
            if lines[i].strip() == "---":
                return "\n".join(lines[i + 1:]).lstrip("\n")
    return text


def team_message(event: dict, skills_dir: Path | None = None) -> str | None:
    """渡すメッセージ。何もしないときは None。skills_dir は skill のフォルダ(テストで差し替える)。"""
    if event.get("tool_name") != "Skill":
        return None
    if role_name((event.get("tool_input") or {}).get("skill")) is None:
        return None
    try:
        body = skill_body(skills_dir or PLUGIN_ROOT / "skills", TEAM)
    except OSError:
        return None
    return f"skill `{TEAM}` も読む。\n{body}"


def main() -> int:
    event = read_event()
    if event is None:
        return 0
    message = team_message(event)
    if message is None:
        return 0
    write_post_tool_use_context(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
