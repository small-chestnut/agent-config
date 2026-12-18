# 0197-1 VS Code では、PL が SE・PG・QA をバックグラウンドで始め、利用者を待つセッションを会話の画面へ引き取らせる

状態: 提案
日付: 2026-12-18
対象: 全体
置き換える: 0103-1 の「`start_session` の `use_worktree: true` でアプリに作らせる」(VS Code のとき)・0071-2 の「`start_session` の effort に high を渡す」(VS Code のとき)
決定者: 利用者

## 前提

1. VS Code の中の Claude Code のセッションには、デスクトップアプリの `start_session` などのセッションを操る道具が無い。
2. Claude Code 2.1.325 の `claude --bg --name <名前> --model <モデル> --effort <effort> [-w <名前>] "<文>"` は、利用者が何も押さずにセッションを始め、`-w` で worktree も作る。`claude agents --json --all` は始めたセッションの `sessionId` を、`claude stop <id>` は止めることを、`claude rm <id>` は一覧から除いて worktree を消すことをする。
3. バックグラウンドのセッションは、VS Code の拡張機能 Claude Code(2.1.352)の Sessions の一覧に出るが、動いている間は会話の画面から送れない。`claude stop` で止めた後に会話の画面で送ると、会話の画面が引き取り、その後も `SendMessage` が行きも帰りも届く(2026-12-18 にこの PC で試した)。
4. `vscode://anthropic.claude-code/open?prompt=<文>` で開いた会話のタブは、文を入力欄に入れるだけで、利用者が送るまで始まらない(拡張機能が、外から渡された文を利用者に確かめさせる作り)。`vscode://anthropic.claude-code/open?session=<sessionId>` は、そのセッションの会話のタブを開く(https://code.claude.com/docs/en/vs-code-settings)。

## 決めたこと

VS Code では、PL が SE・PG・QA を `claude --bg` で(モデルと effort は `--model`・`--effort` で渡して)始め、子セッションが利用者を待つと通知したら、PL がそのセッションを `claude stop` で止めて、`vscode://anthropic.claude-code/open?session=<sessionId>` で会話の画面にそのタブを開き、利用者が送った言葉で会話の画面がそのセッションを引き取る。デスクトップアプリでは、今の `start_session` の手順のまま。

## 捨てた案

1. SE を `open?prompt=` の新しいタブで始める: 始めるたびに利用者が送信を押さないと進まず、利用者がいないときにチームが動かない(前提4)。
2. 利用者がいないときに回すタスクはデスクトップアプリで動かし、VS Code は見ながら進めるタスクだけにする: どちらのアプリでも自動でチームが動かないと困る(理由1)。
3. 利用者が `claude attach` でターミナルから SE と話す: 利用者はターミナルで話すつもりが無い。

## 理由

1. 利用者しか知らない事情: VS Code で動かしても、今のデスクトップアプリより使い勝手を落としたくない。コードが動くのを見られる形にするのだから、いつやるかは関係なく、自動でチームが動くことは、どちらのアプリでもできないと困る。
2. 利用者しか知らない事情: PL と話すと、PL がチームを作って SE に誘導し、今のように SE と要件定義をして、設計を任せたらチームが動き、動いているチームがどこを編集しているかを追える形にしたい。
3. 前提2・3で、この形は、利用者が何も押さずにチームを始めて回し、利用者を待つセッションだけを会話の画面に開いて誘導できる。待っている間に引き取るので、止めても作業は途切れない。
