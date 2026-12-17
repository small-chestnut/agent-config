"""output style agent-config が、プラグインを有効にしたら使われる形になっていることを確かめるテスト。

リポジトリのファイルを使うので medium。
実行(この階層で): python -m unittest tests/medium_test_output_style.py
"""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT_STYLE = ROOT / "claude" / "output-styles" / "agent-config.md"


def front_matter(path):
    text = path.read_text(encoding="utf-8")
    match = re.match(r"---\r?\n(.*?)\r?\n---", text, re.DOTALL)
    if not match:
        raise AssertionError(f"{path} に frontmatter が無い")
    fields = {}
    for line in match.group(1).splitlines():
        key, _, value = line.partition(":")
        fields[key.strip()] = value.strip()
    return fields


class 作った呼び名を書かせないoutput_style(unittest.TestCase):
    """(ADR 0135-1・0190-5)"""

    def test_agent_configのoutput_styleは_プラグインを有効にしたら選ばなくても使われる(self):
        self.assertEqual(front_matter(OUTPUT_STYLE)["force-for-plugin"], "true")

    def test_agent_configのoutput_styleは_既定のコーディング向けの指示を残す(self):
        self.assertEqual(front_matter(OUTPUT_STYLE)["keep-coding-instructions"], "true")


if __name__ == "__main__":
    unittest.main()
