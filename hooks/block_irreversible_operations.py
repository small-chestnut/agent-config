"""取り返しのつかない操作を、走らせる前に止めるか、利用者に確かめさせる(Claude Code の PreToolUse フック)。

Claude Code の permissions の deny と ask と同じ形(`Bash(rm -r*)` のような、ツール名と、* が任意の文字列に当たる型)の
規則をここに並べ、ツールの入力が当たれば permissionDecision で止めるか聞く。両方に当たれば止める。
git push は、型でなく引数で見て、書き方に関わらず force push を止め、--force-with-lease を聞く。
プラグインは permissions を配れないので、フックで同じことをする。
仕様は docs/specs/block_irreversible_operations.py.md。(ADR 0190-4)
"""
import json
import re
import sys
from pathlib import Path

from git_command_args import git_args, split_commands
from hook_event import read_event

SHELLS = ("Bash", "PowerShell")
EDIT_TOOLS = ("Edit", "Write", "MultiEdit", "NotebookEdit")
RULE = re.compile(r"^(?P<tool>[A-Za-z]+)\((?P<spec>.*)\)$", re.DOTALL)

# 止める規則。取り返しのつかない操作。
DENY = (
    "Bash(rm -r*)",
    "Bash(rm -R*)",
    "Bash(rm -fr*)",
    "Bash(rm -fR*)",
    "Bash(rm --recursive*)",
    "Bash(rm * -r*)",
    "Bash(rm * -R*)",
    "Bash(rm * -fr*)",
    "Bash(rm * -fR*)",
    "Bash(rm * --recursive*)",
    "Bash(git reset --hard*)",
    "Bash(git clean*)",
    "Bash(git checkout -- *)",
    "Bash(git stash drop*)",
    "Bash(git stash clear*)",
    "Bash(terraform destroy*)",
    "Bash(trash-empty*)",
    "Bash(trash-rm*)",
    "PowerShell(Remove-Item -Recurse*)",
    "PowerShell(Remove-Item * -Recurse*)",
    "PowerShell(rm -Recurse*)",
    "PowerShell(rd -Recurse*)",
    "PowerShell(git reset --hard*)",
    "PowerShell(git clean*)",
)

# 聞く規則。元に戻せないことがある操作。
ASK = (
    "Bash(git restore *)",
    "PowerShell(git restore *)",
)

# 設定ファイルを書く聞く規則。Claude Code の設定(許可の規則・フックなど)を変える操作。(ADR 0195-1)
ASK_SETTINGS = (
    "Edit(~/.claude/settings.json)",
    "Edit(**/.claude/settings.json)",
    "Edit(**/.claude/settings.local.json)",
)

# リモートの履歴を消す git push の長いフラグ
ERASING_LONG_FLAGS = ("--force", "--mirror", "--prune")
LEASE = "--force-with-lease"

DENY_PUSH_REASON = "リモートの履歴を消す push なので止めた(当たった引数: {arg})。履歴の書き換えを頼まれたら `--force-with-lease` を使う。"
ASK_PUSH_REASON = "リモートの履歴を書き換える push なので、利用者に確かめる(当たった引数: {arg})。"
DENY_REASON = "取り返しのつかない操作なので止めた(当たった規則: {rule})。消すなら `trash` を使う。それでも要る操作なら、利用者に、自分で実行してもらう。"
ASK_REASON = "元に戻せないことがある操作なので、利用者に確かめる(当たった規則: {rule})。"
ASK_SETTINGS_REASON = "Claude Code の設定(許可の規則・フックなど)を変える操作なので、利用者に確かめる(当たった規則: {rule})。"


def command_pattern(spec: str) -> re.Pattern:
    """コマンドの型。* が任意の文字列に当たり、全体が一致する。"""
    return re.compile(".*".join(re.escape(part) for part in spec.split("*")), re.DOTALL)


def path_pattern(spec: str) -> re.Pattern:
    """パスの型。~ はホームのフォルダ、**/ は0個以上のフォルダ、* は / を含まない任意の文字列。"""
    if spec.startswith("~/"):
        spec = Path.home().as_posix() + spec[1:]
    parts = re.split(r"(\*\*/|\*)", spec.replace("\\", "/"))
    regex = "".join({"**/": "(?:.*/)?", "*": "[^/]*"}.get(p) or re.escape(p) for p in parts)
    return re.compile(regex, re.IGNORECASE)


def tool_path(tool_input: dict) -> str | None:
    path = tool_input.get("file_path") or tool_input.get("notebook_path")
    return str(path).replace("\\", "/") if path else None


def hits(rules: tuple[str, ...], tool: str, tool_input: dict) -> str | None:
    """tool とその入力が当たる、最初の規則。当たらなければ None。"""
    commands = None
    for rule in rules:
        match = RULE.match(rule)
        if not match:
            continue
        kind, spec = match["tool"], match["spec"]
        if kind in SHELLS and tool == kind:
            if commands is None:
                commands = split_commands(tool_input.get("command") or "", shell=tool)
            if any(command_pattern(spec).fullmatch(c) for c in commands):
                return rule
        elif kind == "Edit" and tool in EDIT_TOOLS:
            path = tool_path(tool_input)
            if path and path_pattern(spec).fullmatch(path):
                return rule
    return None


def is_erasing(arg: str) -> bool:
    """push の引数が、リモートの履歴を消すものか。ブランチを消す引数(--delete・-d・:<ブランチ>)は数えない。(ADR 0211-1)"""
    if arg.startswith("--"):
        return arg.split("=")[0] in ERASING_LONG_FLAGS
    if arg.startswith("-"):
        return "f" in arg
    return arg.startswith("+")


def is_lease(arg: str) -> bool:
    """push の引数が、利用者に聞く --force-with-lease か。(ADR 0211-1)"""
    return arg.split("=")[0] == LEASE


def push_args(tool: str, tool_input: dict) -> list[str]:
    """コマンドの中の、すべての git push の、push の後ろの引数。"""
    if tool not in SHELLS:
        return []
    commands = split_commands(tool_input.get("command") or "", shell=tool)
    found = (git_args(c, shell=tool) for c in commands)
    return [arg for args in found if args and args[0] == "push" for arg in args[1:]]


def judge(tool: str, tool_input: dict) -> tuple[str, str] | None:
    """("deny" か "ask", 理由)。当たる規則が無ければ None。"""
    rule = hits(DENY, tool, tool_input)
    if rule:
        return "deny", DENY_REASON.format(rule=rule)
    pushed = push_args(tool, tool_input)
    erasing = next(filter(is_erasing, pushed), None)
    if erasing:
        return "deny", DENY_PUSH_REASON.format(arg=erasing)
    rule = hits(ASK, tool, tool_input)
    if rule:
        return "ask", ASK_REASON.format(rule=rule)
    lease = next(filter(is_lease, pushed), None)
    if lease:
        return "ask", ASK_PUSH_REASON.format(arg=lease)
    rule = hits(ASK_SETTINGS, tool, tool_input)
    if rule:
        return "ask", ASK_SETTINGS_REASON.format(rule=rule)
    return None


def main() -> int:
    event = read_event()
    if event is None or not isinstance(event.get("tool_input"), dict):
        return 0
    found = judge(event.get("tool_name") or "", event["tool_input"])
    if found is not None:
        decision, reason = found
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": decision,
            "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
