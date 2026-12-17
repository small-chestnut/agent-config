# reread_team_skill_after_clear.py

## 振る舞い

- `clear_session` を `session_id` が `self` で呼んだ直後(PostToolUse で、`tool_name` が `mcp__ccd_session_mgmt__clear_session`)に、会話の記録(`transcript_path`)で Skill ツールで最後に呼んだ task-team の役割の skill(`task-team-lead`・`task-team-se`・`task-team-pg`・`task-team-qa`。プラグインの名前を付けた `agent-config:task-team-se` の形も同じに扱う)の名前を、プラグインの名前を付けない形で、`${CLAUDE_CONFIG_DIR:-~/.claude}/team-roles/<環境変数 CLAUDE_CODE_HOST_SESSION_ID の値>` に1行で書く。フォルダが無ければ作り、ファイルがあれば上書きする。(ADR 0172-2)
- 話しかけられたとき(UserPromptSubmit)に、そのファイルがあり、中身が役割の skill の名前で、会話の記録に役割の skill を Skill ツールで呼んだ記録が無ければ(記録のファイルがまだ無いか読めないときも)、「このセッションは、会話を消す前に skill `<名前>` の役割だった。ほかのことより先に、skill `<名前>` を Skill ツールで読む。」を、UserPromptSubmit の追加の文脈(`hookSpecificOutput` の `additionalContext`)で Claude に渡す。(ADR 0172-2)
- 環境変数 `CLAUDE_CODE_HOST_SESSION_ID` が無いか、英数字・`_`・`-` のほかの文字を含むとき、`session_id` が `self` でないとき、会話の記録に役割の skill を呼んだ記録が無いか読めないとき(PostToolUse のとき)、ファイルが無いか、中身が役割の skill の名前でないとき(UserPromptSubmit のとき)は、何もしない。
- どの場合も exit 0 で終わる。
