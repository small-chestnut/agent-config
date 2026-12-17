"""毎回読まれる文(claude/rules の全部のファイル。全体の CLAUDE.md と windows.md)の字数の和が、上限以内であることを確かめるテスト。

字数は、プラグインを作るときに消える ADR の番号の括弧を scripts/build_plugin.py の strip_adr で消した後の中身を、
改行も1字と数える(read_text が CRLF を LF にして読む)。(ADR 0171-5・0187-2)
リポジトリのファイルを使うので medium。
実行(この階層で): python -m unittest tests/medium_test_global_claude_md_length.py
"""
import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "claude" / "rules"
LIMIT = 5000


def load_build_plugin():
    spec = importlib.util.spec_from_file_location("build_plugin", ROOT / "scripts" / "build_plugin.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def always_read_files() -> list[Path]:
    """毎回読まれるファイル: claude/rules の全部の md。"""
    return sorted(RULES.glob("*.md"))


class 毎回読まれる文の字数(unittest.TestCase):
    """毎回読まれる量を、行の数でなく字の数で止める。(ADR 0076-1・0090-6・0171-5・0187-2)"""

    def test_claude_rulesの全部のmdはADRの番号を除いた和が5000字以内(self):
        strip_adr = load_build_plugin().strip_adr
        counts = {p.relative_to(ROOT).as_posix(): len(strip_adr(p.read_text(encoding="utf-8")))
                  for p in always_read_files()}
        count = sum(counts.values())
        if count > LIMIT:
            self.fail(
                f"毎回読まれる文(claude/rules の全部のファイル)は ADR の番号の括弧を除いて {count} 字で({counts})、"
                f"上限 {LIMIT} 字を超えています(ADR 0090-6・0171-5・0187-2)。"
                "次の順に減らしてください(ADR 0076-2・0105-1)。"
                "1. まず、振る舞いを変えていない行を消す。"
                "2. 次に、特定の作業でだけ要る行を、その作業の skill(claude/skills)に移す。"
                "3. 字数は、行ごと消すか移して減らす。"
                "4. それでも収まらなければ、足す行と消す候補の行の目的を並べ、"
                "どちらを先にするかを利用者に聞く。"
            )


if __name__ == "__main__":
    unittest.main()
