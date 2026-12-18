# VS Code の中で動くとき(`start_session` が道具に無いとき)

目的: VS Code の中でも、利用者が何も押さずにチームが始まって回り続け、利用者を待つセッションだけが会話の画面に開く(ADR 0197-1)

- 子セッションは、`start_session` の代わりに `claude --bg --name "<英語の短い名前> <役割>" --model <SKILL.md のモデル> --effort high --permission-mode auto "<最初の prompt>"` で開始し、SE には `-w <英語の短い名前>` を足し、PG と QA は SE の worktree に `cd` してから開始する。(ADR 0197-1)
- SE・PG・QA・PL に渡す id は、`ListAgents` に出るセッションの名前にする。(ADR 0197-1)
- `get_session` で取っていた SE の worktree と `sessionId` は、`claude agents --json --all` の SE の行の `cwd` と `sessionId` から取る。(ADR 0197-1)
- 子セッションが利用者を待つと通知したら、そのターンで、`claude agents --json` のそのセッションの `kind` が `background` なら `claude stop <id>` で止め、`code --open-url "vscode://anthropic.claude-code/open?session=<sessionId>"` で会話の画面にそのタブを開き、開いたタブで話すよう利用者に1行で伝える。(ADR 0197-1)
- 会話を圧縮したか消した直後は、`list_sessions` の代わりに、`claude agents --json --all` で名前が ` SE` で終わるセッションのそれぞれに、タスク名とステータスを `SendMessage` で聞き、その返事で進行中のタスクとまだ始めないタスクを組み立て直す。(ADR 0197-1)
- タスクが終わったら、`archive_session` の代わりに、`background` のセッションは `claude stop` と `claude rm` で閉じ、会話の画面に引き取ったセッションは、Sessions の一覧で Archive するよう利用者に1行で伝える。(ADR 0197-1)
- `set_session_title`・`clear_session`・`set_pinned`・`set_session_model`・`set_session_effort` を使う手順は、道具が無いので飛ばし、`continue-team.md` でセッションを作り直すときは、閉じてから同じ名前で開始し直す。(ADR 0197-1)
