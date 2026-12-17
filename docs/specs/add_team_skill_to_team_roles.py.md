# add_team_skill_to_team_roles.py

## 振る舞い

- skill `task-team-lead`・`task-team-se`・`task-team-pg`・`task-team-qa`(プラグインの名前を付けた `agent-config:task-team-se` の形も同じに扱う)を読んだ直後に、プラグインの `skills/task-team/SKILL.md` の、先頭の `---` で囲んだ所を除き、`${CLAUDE_PLUGIN_ROOT}` をプラグインの根のパスに置き換えた本文を、「skill `task-team` も読む。」の次の行から続けて Claude に通知する。(ADR 0083-1・0190-1)
- ほかの skill とツールの後には、何もしない。
- そのファイルが無ければ、何もしない。
