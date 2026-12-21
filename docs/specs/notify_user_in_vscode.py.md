# notify_user_in_vscode.py

## 振る舞い

- VS Code の会話の画面のセッション(`CLAUDE_CODE_ENTRYPOINT` が `claude-vscode`)が利用者を待つと、Windows の通知(バナーと音)を出す。(ADR 0202-1)
- 通知を出す場面と本文は、次の3つ。

| 場面 | 動くフック | 本文 |
|---|---|---|
| ツールを使う許可を求めた | `Notification` の `notification_type` が `permission_prompt` | ツールの使用の許可を待っています |
| 選択肢を出して質問した | `PreToolUse` の `tool_name` が `AskUserQuestion` | 質問への回答を待っています |
| 返答を終えた | `Stop` で、`background_tasks` が空か無い | 返答を終えて、入力を待っています |

- 通知の見出しは、フックの入力の `cwd` のフォルダの名前。
- 通知を押すと、`vscode://anthropic.claude-code/open?session=<フックの入力の session_id>` を開き、VS Code にそのセッションの会話のタブを開く。
- デスクトップアプリのセッション(`claude-desktop`)では、通知を出さない。デスクトップアプリが自分で出すから。(ADR 0202-1)
- バックグラウンドのセッション(`cli`)でも、どの場面でも通知を出さない。動いている間は会話の画面から許可も回答もできず、利用者を待つときは PL に知らせて、PL がそのセッションを止めて会話のタブを開き、PL が返答を終えたときの通知で利用者が気づくから。PL はバックグラウンドのセッションを `--permission-mode auto` か `bypassPermissions` で始めるので、許可を求めて止まることも無い。(ADR 0197-1・0205-1)
- ほかの値(SDK から動かすセッションなど)と、環境変数が無いときも、通知を出さない。
- 前面のウィンドウが VS Code(`Code.exe`)なら、通知を出さない。デスクトップアプリも、アプリが前面のときは通知を出さず、VS Code では会話のタブの点の色で分かるから。
- Windows でなければ、何もしない。
- どの場合も、標準出力に何も書かず、終了コード 0 で終わり、Claude の動きを変えない。通知を出せなくても止めない。(ADR 0142-2)
