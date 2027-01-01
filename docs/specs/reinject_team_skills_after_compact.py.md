# reinject_team_skills_after_compact.py

## 振る舞い

- 会話が圧縮された直後(SessionStart の `source` が `compact`。自動の圧縮と /compact)に、その会話の記録(`transcript_path`)に task-team の役割の skill(`task-team-lead`・`task-team-se`・`task-team-pg`・`task-team-qa`。プラグインの名前を付けた `agent-config:task-team-se` の形も同じに扱う)を Skill ツールで呼んだ記録があれば、インストールされている最新の版のプラグインの `skills/` の、その役割の skill の `SKILL.md` と `task-team/SKILL.md` の、先頭の `---` で囲んだ所を除き、`${CLAUDE_PLUGIN_ROOT}` をその版の根のパスに置き換えた本文を、Claude に渡す。渡す文の skill の名前は、プラグインの名前を付けない形にする。(ADR 0129-1・0154-5・0190-1・0216-3)
- 最新の版は、`plugin.md` の「最新の版」の行で決める。
- 役割が `task-team-lead` なら、下の文の前に、ほかのことより先に `list_sessions`(linked・200件まで)で今あるチームを取り直し、チームごとに、SE の `cwd` の `docs/tasks/<タスク名>.md` のステータス・利用者待ち・ゴールだけを読み、要約と食い違う所は一覧とチケットに従うよう伝える文と、空行を置く。(ADR 0216-2)
- いくつもの役割の skill を呼んだ記録があれば、最後に呼んだ役割にする。
- 渡す文は、「skill `<役割の skill>` と `task-team` を、インストールされている今の本文で読み直す。圧縮の後に付け直された本文と食い違う所は、この本文に従う。」、空行、「skill `<役割の skill>` の本文:」、役割の skill の本文、空行、「skill `task-team` の本文:」、skill `task-team` の本文の順。
- `task-team/SKILL.md` が無ければ、役割の skill の部分だけを渡す。
- 役割の skill の `SKILL.md` が無いとき、記録に役割の skill を Skill ツールで呼んだ記録が無いとき(skill の名前が文に出るだけのときも)、記録が読めないとき、`source` が `compact` でないときは、何もしない。
