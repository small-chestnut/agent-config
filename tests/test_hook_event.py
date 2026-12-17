"""claude/hooks/hook_event.py が、フックの標準入力の JSON を読むテスト。

標準入力を差し替えて同じプロセスで呼ぶので、small。
実行(この階層で): python -m unittest tests/test_hook_event.py
"""
import io
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

hook_event = helpers.load_hook("hook_event")


def read(data: bytes):
    with mock.patch.object(sys, "stdin", io.TextIOWrapper(io.BytesIO(data), encoding="utf-8")):
        return hook_event.read_event()


class フックの入力(unittest.TestCase):
    def test_JSONとして読めない入力は無いものとして扱う(self):
        for data in (b"", b"{", b"not json", "{\"a\": \"あ\"}".encode("cp932")):
            with self.subTest(data=data):
                self.assertIsNone(read(data))

    def test_オブジェクトでないJSONは無いものとして扱う(self):
        for data in (b"[]", b"1", b'"x"', b"null"):
            with self.subTest(data=data):
                self.assertIsNone(read(data))


if __name__ == "__main__":
    unittest.main()
