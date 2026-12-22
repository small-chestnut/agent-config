"""claude/ の下の全部のファイル(誰にでも寄与するファイル)に、モデルの版(`claude-opus-5-5`・`Opus 5.5` の形)が無いテスト。
書いてある版は古くなり、新しい版で動く AI が古い版を使えと読むので、モデルは版を書かずに `opus`・`sonnet` などで指す。

(ADR 0206-1)
実行(この階層で): python -m unittest discover -s tests
"""
import importlib.util
import re
import unittest
from pathlib import Path

# 実行のしかたで tests/ が import の探す所に入らないので、同じ階層のテストのファイルをパスで読む
_spec = importlib.util.spec_from_file_location(
    "test_shared_files_have_no_owner_only_text",
    Path(__file__).resolve().parent / "test_shared_files_have_no_owner_only_text.py",
)
_owner_only = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_owner_only)
shared_files = _owner_only.shared_files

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
