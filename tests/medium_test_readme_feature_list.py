"""README.md の「今ある機能」の一覧が、今ある skill・登録したフックと食い違わないことを確かめるテスト。

README と skill・フックのファイルを読むので medium。
実行(この階層で): python -m unittest discover -s tests -p "*test_*.py"
"""
import json
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

ROOT = helpers.ROOT
SECTION_HEADING = "## 今ある機能"
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
HOOK_IN_COMMAND = re.compile(r"hooks/(\w+\.py)")
FIX = "README の「今ある機能」を直す。"


def feature_section() -> str:
    """README の `## 今ある機能` から、次の `## ` の見出しの前までの文。見出しが無ければ失敗させる。"""
    lines = (ROOT / "README.md").read_text(encoding="utf-8").splitlines()
    if SECTION_HEADING not in lines:
        raise AssertionError(f"README に見出し「{SECTION_HEADING}」が無い。{FIX}")
    rest = lines[lines.index(SECTION_HEADING) + 1:]
    end = next((i for i, line in enumerate(rest) if line.startswith("## ")), len(rest))
    return "\n".join(rest[:end])


def linked_paths() -> set[str]:
    """一覧のリンク先のパス。外のサイトと、ページの中への飛び先は除く。"""
    paths = set()
    for target in LINK.findall(feature_section()):
        if re.match(r"^(https?:|mailto:|#)", target):
            continue
        paths.add(target.split("#")[0].rstrip("/") or target)
    return paths


def skill_paths() -> set[str]:
    found = [p for folder in (ROOT / "claude" / "skills", ROOT / ".claude" / "skills")
             for p in folder.glob("*/SKILL.md")]
    return {p.relative_to(ROOT).as_posix() for p in found}


def hook_paths() -> set[str]:
    registered = json.loads((ROOT / "claude" / "hooks" / "hooks.json").read_text(encoding="utf-8"))
    names = set()
    for groups in registered["hooks"].values():
        for group in groups:
            for hook in group["hooks"]:
                names.update(HOOK_IN_COMMAND.findall(hook.get("command", "")))
    return {f"claude/hooks/{name}" for name in names}


class READMEの機能の一覧(unittest.TestCase):
    """(ADR 0152-1)"""

    def test_READMEの機能の一覧に全部のskillと登録したフックがある(self):
        missing = (skill_paths() | hook_paths()) - linked_paths()
        self.assertFalse(missing, f"一覧に無いパス: {sorted(missing)}。{FIX}")

    def test_READMEの機能の一覧のリンク先はどれも今ある(self):
        gone = {p for p in linked_paths() if not (ROOT / p).exists()}
        self.assertFalse(gone, f"今は無いパス: {sorted(gone)}。{FIX}")


if __name__ == "__main__":
    unittest.main()
