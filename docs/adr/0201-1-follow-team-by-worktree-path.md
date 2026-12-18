# 0201-1 エディタに表示するチームは、チームの作業フォルダ(worktree)のパスで、File Change Follower が開くファイルを絞って選ぶ

状態: 置き換え済み(0201-2)
日付: 2026-12-18
対象: 全体
決定者: Claude

## 前提

1. File Change Follower 0.3.2 は、書き換わったファイルを、VS Code で開いたフォルダからの相対パスと、設定 `fileChangeFollower.includePatterns`・`excludePatterns` の glob だけでエディタに開くかを決め、設定が変わるとすぐ読み直す(配布物の `out/changeFollower.js` と `out/extension.js` を 2026-12-18 に読んだ)。誰が書き換えたかは見ない。
2. task-team では、1つのタスクの SE・PG・QA が、同じ worktree(`.claude/worktrees/<名前>`)で書き換え、タスクごとに worktree が違う。

## 決めたこと

VS Code で書き換えをエディタに表示するチームを選ぶと、チームの一覧の拡張機能が、そのチームの worktree の下だけを `fileChangeFollower.includePatterns` に入れ(ワークスペースの設定。開いたフォルダの `.vscode/settings.json` に書かれる)、選べる単位はチームで、役割では選べない。

## 捨てた案

1. 役割(PG だけなど)を選んで表示する: 同じチームの役割は同じ worktree で書き換え、File Change Follower はパスでしか分けられない(前提1・2)。
2. 書き換えをエディタに開く拡張機能を自作し、書き換えたセッションで分ける: 既にある File Change Follower で済む(0197 の R5「既にあるもので済まない所だけ作る」)。
3. ユーザーの設定に書く: 相対パスの glob が、ほかのリポジトリを開いたウィンドウにも効き、そこでは何もエディタに開かなくなる。

## 理由

1. 選んだチームの書き換えだけにエディタが飛ぶ(0197 の R14-1)には、チームごとに違う worktree のパスで絞れば足りる(前提1・2)。
2. 役割で分けるには、File Change Follower の作りか、task-team の worktree の分け方を変える要があり、R14-1 はチームを選べれば満たす。
3. 利用者は、役割では選べないこの案に同意した(2026-12-18)。
