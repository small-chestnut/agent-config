"""claude/hooks/reinject_team_skills_after_compact.py が、圧縮の直後に今の役割の skill と task-team の本文を渡すテスト。

仕様は docs/specs/reinject_team_skills_after_compact.py.md。(ADR 0129-1・0154-5・0190-1・0216-2・0216-3)
一時フォルダに、プラグインの形(hooks/ と skills/)と記録を置き、そのフックを別のプロセスで走らせるので、medium。
実行(この階層で): python -m unittest tests/medium_test_reinject_team_skills_after_compact.py
"""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

ROOT = helpers.ROOT
SCRIPT = helpers.HOOKS / "reinject_team_skills_after_compact.py"
# SessionStart フックの出力の上限(字)。超えた分は先頭 2,000 字しか渡らない。出典: https://code.claude.com/docs/en/hooks.md
HOOK_OUTPUT_LIMIT = 10000

LEAD = "---\nname: task-team-lead\ndescription: PL の手順。\n---\n\n# PL の原則\n\n- PL の行\n"
TEAM = "---\nname: task-team\ndescription: 知らせる規則。\n---\n\n# チームの原則\n\n- チームの行\n"


def header(role_skill):
    return f"skill `{role_skill}` と `task-team` を、インストールされている今の本文で読み直す。圧縮の後に付け直された本文と食い違う所は、この本文に従う。"


def skill_call(skill):
    return {"type": "assistant", "message": {"content": [
        {"type": "text", "text": "呼ぶ"},
        {"type": "tool_use", "id": "toolu_x", "name": "Skill", "input": {"skill": skill}}]}}


def text_line(text):
    return {"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}}


class 圧縮の後に役割のskillを渡す(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.plugin = self.root / "plugin"
        shutil.copytree(helpers.HOOKS, self.plugin / "hooks", ignore=shutil.ignore_patterns("__pycache__"))
        self.record = self.root / "record.jsonl"
        self.env = dict(os.environ, CLAUDE_CONFIG_DIR=str(self.root / "config"))

    def put_skill(self, name, text):
        folder = self.plugin / "skills" / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "SKILL.md").write_text(text, encoding="utf-8")

    def put_skills(self):
        self.put_skill("task-team-lead", LEAD)
        self.put_skill("task-team", TEAM)

    def put_record(self, lines):
        body = "\n".join(line if isinstance(line, str) else json.dumps(line, ensure_ascii=False) for line in lines)
        self.record.write_text(body + "\n", encoding="utf-8")

    def run_hook(self, source="compact", script=None, record=None):
        event = {"hook_event_name": "SessionStart", "source": source,
                 "transcript_path": str(record or self.record)}
        result = helpers.run_script(script or self.plugin / "hooks" / SCRIPT.name, event=event, timeout=30, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        return result.stdout.decode("utf-8")

    def test_PLのskillを呼んだ会話が圧縮されたらPLのskillとtask_teamの本文を渡す(self):
        self.put_skills()
        self.put_record([text_line("始め"), skill_call("task-team-lead")])
        out = self.run_hook()
        recheck, _, rest = out.strip().partition("\n\n")
        self.assertTrue(recheck.startswith("圧縮の要約は、今あるチームを全部正しく書いているとは限らない。"), out)
        self.assertIn("1. `list_sessions` を、`linked` を true、`limit` を 200 にして呼ぶ。", recheck)
        self.assertIn(f"`{self.plugin.resolve().as_posix()}/skills/task-team-lead/vscode.md`", recheck)
        expected = (f"{header('task-team-lead')}\n\nskill `task-team-lead` の本文:\n# PL の原則\n\n- PL の行\n\n"
                    "skill `task-team` の本文:\n# チームの原則\n\n- チームの行")
        self.assertEqual(rest, expected)

    def test_新しい版がインストールされていれば_その版の本文を渡す(self):
        self.put_skills()
        self.put_record([skill_call("task-team-lead")])
        new = self.root / "new"
        for name in ("task-team-lead", "task-team"):
            (new / "skills" / name).mkdir(parents=True)
            (new / "skills" / name / "SKILL.md").write_text(
                f"- 新しい {name} ${{CLAUDE_PLUGIN_ROOT}}/x\n", encoding="utf-8")
        installed = self.root / "config" / "plugins" / "installed_plugins.json"
        installed.parent.mkdir(parents=True)
        installed.write_text(json.dumps({"plugins": {"agent-config@agent-config": [
            {"installPath": str(self.plugin), "lastUpdated": "2026-12-31T00:00:00.000Z"},
            {"installPath": str(new), "lastUpdated": "2027-01-01T00:00:00.000Z"}]}}), encoding="utf-8")
        out = self.run_hook()
        root = new.resolve().as_posix()
        self.assertIn(f"`{root}/skills/task-team-lead/vscode.md`", out)
        self.assertIn(f"- 新しい task-team-lead {root}/x", out)
        self.assertIn(f"- 新しい task-team {root}/x", out)
        self.assertNotIn("PL の行", out)

    def test_SE_PG_QAのskillを呼んだ会話が圧縮されたら_その役割のskillとtask_teamの本文を入れる(self):
        self.put_skill("task-team", TEAM)
        for role in ("task-team-se", "task-team-pg", "task-team-qa"):
            with self.subTest(role=role):
                self.put_skill(role, f"---\nname: {role}\n---\n\n- {role} の行\n")
                self.put_record([skill_call(role)])
                expected = (f"{header(role)}\n\nskill `{role}` の本文:\n- {role} の行\n\n"
                            "skill `task-team` の本文:\n# チームの原則\n\n- チームの行")
                self.assertEqual(self.run_hook().strip(), expected)

    def test_プラグインの名前を付けたskillの名前も役割として扱い_渡す文の名前は付けない形にする(self):
        self.put_skills()
        self.put_record([skill_call("agent-config:task-team-lead")])
        out = self.run_hook()
        self.assertIn("\n\n" + header("task-team-lead"), out)
        self.assertIn("skill `task-team-lead` の本文:\n# PL の原則", out)

    def test_渡す本文の_CLAUDE_PLUGIN_ROOT_はプラグインの根のパスに置き換える(self):
        self.put_skill("task-team-lead", "---\nname: x\n---\n\npython ${CLAUDE_PLUGIN_ROOT}/skills/x/y.py\n")
        self.put_skill("task-team", TEAM)
        self.put_record([skill_call("task-team-lead")])
        out = self.run_hook()
        self.assertIn(f"python {self.plugin.resolve().as_posix()}/skills/x/y.py", out)
        self.assertNotIn("CLAUDE_PLUGIN_ROOT", out)

    def test_渡す本文から先頭のfrontmatterを除く(self):
        self.put_skills()
        self.put_record([skill_call("task-team-lead")])
        out = self.run_hook()
        self.assertNotIn("description:", out)
        self.assertNotIn("---", out)

    def test_圧縮でないSessionStartでは何も渡さない(self):
        self.put_skills()
        self.put_record([skill_call("task-team-lead")])
        for source in ("startup", "resume", "clear", "fork"):
            with self.subTest(source=source):
                self.assertEqual(self.run_hook(source=source), "")

    def test_役割のskillを呼んでいない会話では何も渡さない(self):
        self.put_skills()
        cases = {
            "ほかのskillを呼んだ": [skill_call("write-spec")],
            "語が文に出るだけ": [text_line('{"name":"Skill","input":{"skill":"task-team-lead"}} を呼ぶ'),
                                  {"type": "user", "message": {"content": "task-team-lead を読んで"}}],
            "文字列の中身": [{"type": "user", "message": {"content": [
                {"type": "tool_result", "content": '"name":"Skill","input":{"skill":"task-team-lead"}'}]}}],
        }
        for name, lines in cases.items():
            with self.subTest(name=name):
                self.put_record(lines)
                self.assertEqual(self.run_hook(), "")

    def test_記録が読めなければ何も渡さない(self):
        self.put_skills()
        self.assertEqual(self.run_hook(record=self.root / "none.jsonl"), "")

    def test_役割のskillのSKILL_mdが無ければ何も渡さない(self):
        self.put_skill("task-team", TEAM)
        self.put_record([skill_call("task-team-lead")])
        self.assertEqual(self.run_hook(), "")

    def test_今の役割のskillとtask_teamの本文を合わせて渡す文が10000字以下(self):
        for role in ("task-team-lead", "task-team-se", "task-team-pg", "task-team-qa"):
            with self.subTest(role=role):
                self.put_record([skill_call(role)])
                out = self.run_hook(script=SCRIPT)
                self.assertIn(f"skill `{role}` の本文:", out)
                self.assertLessEqual(
                    len(out), HOOK_OUTPUT_LIMIT,
                    f"渡す文が {len(out)} 字で、SessionStart フックの出力の上限 {HOOK_OUTPUT_LIMIT} 字を超え、先頭 2,000 字しか渡りません。")


if __name__ == "__main__":
    unittest.main()
