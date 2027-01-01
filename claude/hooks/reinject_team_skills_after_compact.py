"""task-team の役割の会話が圧縮された直後に、今の役割の skill と skill task-team の本文を Claude に渡す(Claude Code の SessionStart フック。ADR 0129-1・0154-5)。

仕様は docs/specs/reinject_team_skills_after_compact.py.md。
source が compact のときだけ動く。会話の記録(transcript_path)を1行ずつ JSON として読み、
Skill ツールで task-team-lead・task-team-se・task-team-pg・task-team-qa のどれかを呼んだ記録があれば、
インストールされている最新の版のプラグインの skills/ の、最後に呼んだ役割の skill と task-team の SKILL.md の、
先頭の --- で囲んだ所を除き、${CLAUDE_PLUGIN_ROOT} をプラグインの根のパスに置き換えた本文を標準出力に書く。
プラグインの名前を付けた skill の名前(agent-config:task-team-se)も同じに扱い、渡す文の名前は付けない形にする。(ADR 0190-1)
役割が task-team-lead なら、その前に、今あるチームを確かめ直すよう伝える文を置く。(ADR 0216-2)
何もしないときは何も書かない。どの場合も exit 0。
"""
import json
import sys
from pathlib import Path

from add_team_skill_to_team_roles import (
    PLUGIN_ROOT,
    TEAM,
    role_name,
    skill_body,
)
from hook_event import read_event
from latest_plugin import latest_plugin_root

LEAD = "task-team-lead"
RECHECK_TEAMS = """\
圧縮の要約は、今あるチームを全部正しく書いているとは限らない。ほかのことより先に、次の順で、今あるチームと、それぞれがしていることを確かめる。
1. `list_sessions` を、`linked` を true、`limit` を 200 にして呼ぶ。タイトルに「 SE」の付くセッションの1つ1つが、今あるチーム。
2. チームごとに、その SE の `cwd` に `docs/tasks/<タスク名>.md` があれば、「ステータス: 」と「利用者待ち: 」の行と「ゴール」の節だけを読む。無ければ、そのチームがしていることが要約に無いときだけ、SE に `SendMessage` で聞く。
3. 要約と食い違う所は、一覧とチケットに従う。
`list_sessions` が道具に無ければ、1と2の代わりに、`${CLAUDE_PLUGIN_ROOT}/skills/task-team-lead/vscode.md` の、会話を圧縮した直後の行に従う。
"""


def role_of(item) -> str | None:
    """item が Skill ツールで役割の skill を呼んだ記録なら、その skill の名前。"""
    if (isinstance(item, dict) and item.get("type") == "tool_use" and item.get("name") == "Skill"
            and isinstance(item.get("input"), dict)):
        return role_name(item["input"].get("skill"))
    return None


def called_role(record_path) -> str | None:
    """記録で、Skill ツールで最後に呼んだ役割の skill。無いか、読めなければ None。"""
    role = None
    try:
        with open(record_path, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except ValueError:
                    continue
                message = row.get("message") if isinstance(row, dict) else None
                content = message.get("content") if isinstance(message, dict) else None
                if isinstance(content, list):
                    for item in content:
                        role = role_of(item) or role
    except (OSError, ValueError):
        return None
    return role


def read_body(skills_dir: Path, name: str) -> str | None:
    try:
        return skill_body(skills_dir, name).rstrip("\n")
    except (OSError, ValueError):
        return None


def reinject_message(event: dict) -> str | None:
    """渡す文。何もしないときは None。"""
    if event.get("source") != "compact":
        return None
    role = called_role(event.get("transcript_path") or "")
    if role is None:
        return None
    plugin_root = latest_plugin_root(PLUGIN_ROOT)
    skills_dir = plugin_root / "skills"
    body = read_body(skills_dir, role)
    if body is None:
        return None
    header = (f"skill `{role}` と `{TEAM}` を、インストールされている今の本文で読み直す。"
              "圧縮の後に付け直された本文と食い違う所は、この本文に従う。")
    parts = [RECHECK_TEAMS.rstrip("\n").replace("${CLAUDE_PLUGIN_ROOT}", plugin_root.as_posix())] if role == LEAD else []
    parts += [header, f"skill `{role}` の本文:\n{body}"]
    team = read_body(skills_dir, TEAM)
    if team is not None:
        parts.append(f"skill `{TEAM}` の本文:\n{team}")
    return "\n\n".join(parts)


def main() -> int:
    event = read_event()
    if event is None:
        return 0
    message = reinject_message(event)
    if message is not None:
        sys.stdout.buffer.write((message + "\n").encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
