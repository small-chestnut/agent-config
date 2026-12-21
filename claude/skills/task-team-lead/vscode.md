# VS Code の中で動くとき(`start_session` が道具に無いとき)

目的: VS Code の中でも、利用者が何も押さずにチームが始まって回り続け、利用者を待つセッションだけが会話の画面に開く(ADR 0197-1)

- PL は、VS Code の中で動くときの最初のターンで、`python <このファイルのあるフォルダ>/../../vscode-team-list/install_team_list.py` を走らせ、「入れました」と出たら、VS Code のウィンドウを読み直して左の「チーム」を開けば、デスクトップアプリの左の一覧と同じ並びと点でセッションが並び、会話のタブを切り替えると、そのセッションの書き換えが会話の右のエディタに出ることと、File Change Follower は切っておくことを、利用者に1行で伝える。(ADR 0200-1・0201-2・0201-3)
- PL は、VS Code の中で動くときの最初のターンで、Claude Code のユーザーの設定の `modelSettings` で、SKILL.md で役割に決めたモデルのどれかの `effortLevel` が high でなければ、VS Code で開いたそのモデルのチームの会話が high で動かないことを、VS Code のユーザーの設定で `claudeCode.allowDangerouslySkipPermissions` が true で `claudeCode.initialPermissionMode` が `bypassPermissions` でなければ、デスクトップアプリでバイパスで動くチームの会話を VS Code で開くと、役割の間のメッセージが保留されることを、利用者に1行で伝える。(ADR 0205-1・0205-4)
- 子セッションは、`start_session` の代わりに `claude --bg --name "<SKILL.md の title と同じ名前>" --model <SKILL.md でその役割に決めたモデル> --effort high --permission-mode <VS Code のユーザーの設定で claudeCode.allowDangerouslySkipPermissions が true で claudeCode.initialPermissionMode が bypassPermissions なら bypassPermissions、ほかは auto> "<最初の prompt>"` で開始し、SE にだけ `-w <英語の短い名前>` を足し、PG と QA は、SE の行の `cwd`(下の行で取る SE の worktree)に `cd` してから開始する。(ADR 0197-1・0205-1)
- SE・PG・QA・PL に渡す id(`SendMessage` の宛先)は、`ListAgents` の各行の先頭に出るセッションの名前にする。(ADR 0197-1)
- `get_session` で取っていた SE の worktree と `sessionId` は、`claude agents --json` の、`name` が `<英語の短い名前> SE` の行の `cwd` と `sessionId` から取る。(ADR 0197-1)
- 子セッションが利用者を待つと通知したら、そのターンで、`claude agents --json` のそのセッションの行を見て、`kind` が `background` のときだけ `claude stop <その行の id>` で止め、どちらの `kind` でも、`code --open-url "vscode://anthropic.claude-code/open?session=<その行の sessionId>"` で会話の画面にそのタブを開き、開いたタブで話すよう利用者に1行で伝える。(ADR 0197-1)
- 会話を圧縮したか消した直後は、`list_sessions` の代わりに、`claude agents --json` で `name` の末尾が「 SE」のセッションのそれぞれに、タスク名とステータスを `SendMessage` で聞き、その返事で進行中のタスクとまだ始めないタスクを組み立て直す。(ADR 0197-1)
- タスクが終わったら、`archive_session` の代わりに、`kind` が `background` のセッションは `claude stop` の後に `claude rm` で閉じ、`interactive`(会話の画面に引き取った)のセッションは、Sessions の一覧で Archive するよう利用者に1行で伝える。(ADR 0197-1)
- VS Code の中では `set_session_title`・`clear_session`・`set_pinned`・`set_session_model`・`set_session_effort` が無いので、それを使う手順は飛ばし、`continue-team.md` でセッションを作り直すときは、上の行の手順で閉じてから、同じ `--name` で開始し直す。(ADR 0197-1)
