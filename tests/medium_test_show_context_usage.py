"""claude/hooks/show_context_usage.py が、利用者の発言のたびに、コンテキストの使用量を Claude に伝えるテスト。

仕様は docs/specs/show_context_usage.py.md。(ADR 0187-3)
一時フォルダに記録を置き、フックを別のプロセスで走らせるので、medium。
実行(この階層で): python -m unittest tests/medium_test_show_context_usage.py
"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

SCRIPT = helpers.HOOKS / "show_context_usage.py"


def answer(input_tokens, cache_read, cache_creation):
    """使用量の入った Claude の応答の、記録の1行。"""
    return {"type": "assistant", "message": {
        "content": [{"type": "text", "text": "応答"}],
        "usage": {"input_tokens": input_tokens, "cache_read_input_tokens": cache_read,
                  "cache_creation_input_tokens": cache_creation, "output_tokens": 500}}}


class コンテキストの使用量を伝える(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.record = Path(tmp.name) / "record.jsonl"

    def put_record(self, lines):
        body = "\n".join(line if isinstance(line, str) else json.dumps(line, ensure_ascii=False) for line in lines)
        self.record.write_text(body + "\n", encoding="utf-8")

    def run_hook(self, record=None):
        event = {"hook_event_name": "UserPromptSubmit", "prompt": "進めて",
                 "transcript_path": str(record or self.record)}
        result = helpers.run_script(SCRIPT, event=event, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode("utf-8")

    def test_最後の応答の3つの使用量の和を万の単位で伝える(self):
        self.put_record([answer(1, 2000, 3000), {"type": "user", "message": {"content": "次"}},
                         answer(100, 120000, 3456)])
        out = json.loads(self.run_hook())
        specific = out["hookSpecificOutput"]
        self.assertEqual(specific["hookEventName"], "UserPromptSubmit")
        self.assertIn("コンテキストの使用量: 12.4万トークン。", specific["additionalContext"])

    def test_万の単位は小数1桁に丸める(self):
        self.put_record([answer(0, 99999, 0)])
        out = json.loads(self.run_hook())
        self.assertIn("コンテキストの使用量: 10.0万トークン。", out["hookSpecificOutput"]["additionalContext"])

    def test_使用量の入っていない行は飛ばし_その前の使用量を伝える(self):
        self.put_record([answer(10, 50000, 0), "壊れた行", {"type": "user", "message": {"content": "次"}},
                         {"type": "assistant", "message": {"content": [{"type": "text", "text": "使用量なし"}]}}])
        out = json.loads(self.run_hook())
        self.assertIn("5.0万トークン", out["hookSpecificOutput"]["additionalContext"])

    def test_API失敗や中断の応答は飛ばし_その前の使用量を伝える(self):
        synthetic = {"type": "assistant", "message": {
            "model": "<synthetic>", "content": [{"type": "text", "text": "中断"}],
            "usage": {"input_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
        self.put_record([answer(10, 50000, 0), synthetic])
        out = json.loads(self.run_hook())
        self.assertIn("5.0万トークン", out["hookSpecificOutput"]["additionalContext"])

    def test_記録が無いときは何も伝えない(self):
        self.assertEqual(self.run_hook(record=self.record.with_name("none.jsonl")).strip(), "")

    def test_使用量の入った応答が無いときは何も伝えない(self):
        self.put_record([{"type": "user", "message": {"content": "始め"}}, "壊れた行"])
        self.assertEqual(self.run_hook().strip(), "")

    def test_標準入力が読めないときも_何も伝えず_終了コード0(self):
        result = helpers.run_script(SCRIPT, event="壊れた入力", timeout=30)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.decode("utf-8").strip(), "")


if __name__ == "__main__":
    unittest.main()
