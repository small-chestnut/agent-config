# 0128-1 自動の書き換えの定期タスクは、権限モード Auto で走らせる

状態: 置き換え済み(0140-1)
日付: 2026-12-03
対象: auto-rewrite-prompts

## 決めたこと

skill `auto-rewrite-prompts` を走らせる、利用者の PC の Claude デスクトップの定期タスクは、権限モードを Auto にする。

## 捨てた案

1. Manual(既定): `git push` など、ほとんどのコマンドで承認を聞き、利用者のいない深夜の回が止まる。
2. Accept edits と、1回目に聞かれた操作への Always allow: 1回目に出たコマンドだけが通る。skill の手順には、コミットメッセージやインストールの呼び方のように、回ごとに形が変わりうるコマンドがあり、形の違うコマンドが出た回は、承認待ちで止まる。
3. Bypass permissions: 利用者のいない回に、AI がプロンプトの安全の行も書き換える(ADR 0126-3)のに、操作を止めるのが deny とフックだけになる。
4. タスクの権限モードを変えず、Claude Code の設定のままにする: 走るモードが、そのときの全体の設定しだいで変わり、どのモードで走ったかを、定期タスクの画面から読み取れない。

## 理由

1. 利用者の理由: SE が Manual のほかの3つ(Auto・Accept edits・Bypass permissions)を並べて Auto を勧め、利用者が「1. Auto」と答えた(タスク 0128 の R3)。
2. 定期タスクの回は、承認を聞く所で止まって待ち、答えは利用者が後でその回の会話を開いてするしかない(https://code.claude.com/docs/en/desktop-scheduled-tasks)。止まった回は、main に取り込まれない(タスク 0128 の R2)。
3. Auto は、分類器が操作を1つずつ見て決める。既定で、既定のブランチへの push は通し、force push・`git reset --hard`・`git clean -fd` は止める。分類器が止めた操作は、承認を聞かずに理由を Claude に返し、Claude は続ける。`permissions.deny` は、分類器より先に止める(https://code.claude.com/docs/en/permission-modes ・ https://code.claude.com/docs/en/auto-mode-config)。skill の取り込みのコマンド(`git -C <main を出しているフォルダ> merge`・`push origin main`)は通り、PC の deny(再帰の削除・force push など)は残る。
4. Auto でも承認を聞いて止まるのは、`permissions.ask` の規則に当たる操作(PC の全体の設定では `git restore`・`git push --force-with-lease`)と、分類器が3回続けてか合わせて 20 回止めた後(https://code.claude.com/docs/en/auto-mode-config ・ https://code.claude.com/docs/en/permission-modes)。
5. Auto は、モデルによって使えない(Opus 4.5・Sonnet 4.5・Haiku 4.5 など。https://code.claude.com/docs/en/permission-modes)。定期タスクのモデルを Auto の使えないモデルにすると、Auto で保存しても下のモードで走る(定期タスクの MCP のツールの説明)ので、モデルを替えるときは、Auto が使えるかを確かめる。
