# remind_stop_tasks_after_archive_refused.py

## 振る舞い

- `archive_session` が、動いている作業があること(エラーの文に `still has live work` がある)を理由に失敗した直後に、「タスクを終えたチームの子セッションなら、その子セッションに、残ったバックグラウンドタスクを止めるよう `SendMessage` で頼み、そのターンが終わってから `archive_session` で閉じ直す。(ADR 0149-1)」を Claude に通知する。(ADR 0149-1)
- ほかの理由で失敗した `archive_session` の後と、ほかのツールが失敗した後には、何も通知しない。
