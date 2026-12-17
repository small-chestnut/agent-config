"""セッションの始めに、全体の CLAUDE.md を Claude に読ませるフック(Claude Code の SessionStart フック)。

プラグインの rules/CLAUDE.md の中身を、起動・/clear・圧縮の後に、追加の文脈で渡す。
Windows で動いているときだけ、rules/windows.md を続ける。再開・fork と、CLAUDE.md が無いときは何も渡さない。
仕様は docs/specs/load_global_rules.py.md。(ADR 0190-2)
"""
import sys
from pathlib import Path

from hook_event import read_event, write_additional_context

RULES = Path(__file__).resolve().parents[1] / "rules"
SOURCES = ("startup", "clear", "compact")


def read_rule(name: str, rules: Path) -> str | None:
    try:
        return (rules / name).read_text(encoding="utf-8").strip("\n")
    except OSError:
        return None


def rules_message(event: dict, rules: Path = RULES, platform: str = sys.platform) -> str | None:
    """渡す文。何も渡さないときは None。"""
    if event.get("source") not in SOURCES:
        return None
    claude_md = read_rule("CLAUDE.md", rules)
    if claude_md is None:
        return None
    windows_md = read_rule("windows.md", rules) if platform == "win32" else None
    return "\n\n".join(p for p in (claude_md, windows_md) if p)


def main() -> int:
    event = read_event()
    if event is None:
        return 0
    message = rules_message(event)
    if message is not None:
        write_additional_context("SessionStart", message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
