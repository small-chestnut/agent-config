# keep_role_effort_in_vscode.ts

## 振る舞い

- VS Code の拡張機能で開いた会話(環境変数 `CLAUDE_CODE_ENTRYPOINT` が `claude-vscode`)で、task-team の役割の会話の応答を、役割に決めた effort で API に送る。`task-team-lead`・`task-team-se`・`task-team-qa` は high、`task-team-pg` は low。(ADR 0207-1・0207-3)
- 役割は、会話の記録のファイルで最後に読んだ、上の4つの skill のどれかで決める。Claude が Skill ツールで読んだものも、利用者が `/` で打って読ませたものも、圧縮の前に読んだものも数える。役割の skill を読ませたターンの最初の応答は、まだ役割が決まっていないので、effort を変えない。プラグインの名前を付けた skill の名前(`agent-config:task-team-pg`)も同じに扱う。
- 役割の skill を読んでいない会話・サブエージェントの応答・VS Code の拡張機能でない会話の effort は、変えない。(ADR 0207-3)
- 利用者が VS Code の画面で effort を選び直しても、役割の会話は役割の effort のまま。画面に出る effort とは違うことがある。(ADR 0207-3)
