"""claude/ の下の全部のファイル(誰にでも寄与するファイル)に、モデルの版(`claude-opus-5-5`・`Opus 5.5` の形)が無いテスト。
書いてある版は古くなり、新しい版で動く AI が古い版を使えと読むので、モデルは版を書かずに `opus`・`sonnet` などで指す。

(ADR 0206-1)
実行(この階層で): python -m unittest discover -s tests
"""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_shared_files_have_no_owner_only_text import shared_files

MODEL_VERSION = re.compile(r"(?i)\b(opus|sonnet|haiku|fable)[ -]?\d")


class 配るファイルのモデルの指定(unittest.TestCase):
    def test_配るファイルにモデルの版が無い(self):
        files = shared_files()
        self.assertTrue(files)
        for rel, text in files:
            with self.subTest(file=rel):
                self.assertEqual([m.group(0) for m in MODEL_VERSION.finditer(text)], [])


if __name__ == "__main__":
    unittest.main()
