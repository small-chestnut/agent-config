"""claude/hooks/add_team_skill_to_team_roles.py が、役割の skill の後に task-team を渡すテスト。

仕様は docs/specs/add_team_skill_to_team_roles.py.md。
一時フォルダに SKILL.md を置いて読む。一時ファイルを使うので medium。
実行(この階層で): python -m unittest discover -s tests -p "*test_*.py"
"""
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import helpers

SCRIPT = helpers.HOOKS / "add_team_skill_to_team_roles.py"
hook = helpers.load_hook("add_team_skill_to_team_roles")

SKILL = "---\nname: task-team\ndescription: 知らせる規則。\n---\n\n# 原則1\n\n- 行1\n"
WITH_ROOT = "---\nname: task-team\n---\n\npython ${CLAUDE_PLUGIN_ROOT}/skills/x/y.py\n"


def event(skill):
    return {"tool_name": "Skill", "tool_input": {"skill": skill}}


class チームの規則を渡す(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.dir.cleanup)
        self.skills = Path(self.dir.name) / "skills"
        self.skills.mkdir()

    def put_skill(self, text=SKILL):
        folder = self.skills / "task-team"
        folder.mkdir()
        (folder / "SKILL.md").write_text(text, encoding="utf-8")

    def test_PLとSEとPGとQAのskillを読んだ後にtask_teamの本文を渡す(self):
        self.put_skill()
        for skill in ("task-team-lead", "task-team-se", "task-team-pg", "task-team-qa"):
            with self.subTest(skill=skill):
                message = hook.team_message(event(skill), self.skills)
                self.assertEqual(message, "skill `task-team` も読む。\n# 原則1\n\n- 行1")

    def test_プラグインの名前を付けたskillの名前も役割として扱う(self):
        self.put_skill()
        for skill in ("agent-config:task-team-lead", "agent-config:task-team-se",
                      "agent-config:task-team-pg", "agent-config:task-team-qa"):
            with self.subTest(skill=skill):
                self.assertEqual(hook.team_message(event(skill), self.skills),
                                 "skill `task-team` も読む。\n# 原則1\n\n- 行1")

    def test_本文の_CLAUDE_PLUGIN_ROOT_をプラグインの根のパスに置き換える(self):
        self.put_skill(WITH_ROOT)
        message = hook.team_message(event("task-team-se"), self.skills)
        self.assertEqual(message, f"skill `task-team` も読む。\npython {self.skills.parent.as_posix()}/skills/x/y.py")

    def test_ほかのskillを読んだ後には何も渡さない(self):
        self.put_skill()
        for skill in ("task-team", "draw-figure", "agent-config:task-team", "other:task-team-se"):
            with self.subTest(skill=skill):
                self.assertIsNone(hook.team_message(event(skill), self.skills))

    def test_task_teamのSKILL_mdが無ければ何も渡さない(self):
        self.assertIsNone(hook.team_message(event("task-team-se"), self.skills))

    def test_渡す本文から先頭のfrontmatterを除く(self):
        self.put_skill()
        message = hook.team_message(event("task-team-pg"), self.skills)
        self.assertNotIn("description:", message)
        self.assertNotIn("---", message)


if __name__ == "__main__":
    unittest.main()
