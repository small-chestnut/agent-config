# 0205-vscode-multi-session-fixes VS Code でマルチセッションがうまく動かない所を直す

ステータス: 設計中
PC: Reo-Desktop

## 進捗

- 利用者待ち: デスクトップアプリで始めたチームの会話を、VS Code の一覧で押したときにどちらのアプリで開くか [0205-vscode-multi-session-fixes SE](#local_52be1af2-9421-4feb-b193-a7542b6bc97d)
- [/] 1. やり方を決める(完了条件: 3つの不具合の直し方が設計の節に書いてある)

## ゴール

VS Code で task-team を動かすとき、セッションの会話がデスクトップアプリと同じになり、役割の間のメッセージが届き、開いたセッションの effort が変わらないようにする。

範囲外: VS Code の Claude の拡張機能とデスクトップアプリそのものの作り。

## 要件

### R1 1つの会話を、2つのアプリで同時に動かさない

- 要件: VS Code のチームの一覧で会話を開いても、同じ会話を、デスクトップアプリと VS Code の2つのプロセスが同時に動かさない。
- 決定者: Claude
- なぜ: 利用者が「セッションが同期されない」「PLとSE/PG/QAで通信がうまくできてないように見える」と言った。2つのプロセスが同じ会話の記録に別々に書き足すので、片方のアプリにもう片方の会話が出ず、ほかのセッションからのメッセージはデスクトップアプリのプロセスにだけ届く。
- 受け入れ条件 R1-1: デスクトップアプリで動いている会話を、VS Code のチームの一覧で押した後に、`claude agents --json` に、その sessionId の行が2つ出ない。

### R2 役割の間のメッセージが、保留されずに届く

- 要件: VS Code の会話の画面で話しているセッションが送ったメッセージが、相手のセッションで保留されずに届く。
- 決定者: Claude
- なぜ: 利用者が「PLとSE/PG/QAで通信がうまくできてないように見える」と言った。
- 受け入れ条件 R2-1: VS Code で話しているセッションから、同じチームのセッションに `SendMessage` で送ると、「held by the receiving session」が出ない。

### R3 VS Code で開いても effort が変わらない

- 要件: VS Code の会話の画面でセッションを開いても、そのセッションを始めたときの effort のまま動く。
- 決定者: Claude
- なぜ: 利用者が「vscode側でセッションを開くと、effortがmediumになる」と言った。task-team の役割は high で動かすと決めている。
- 受け入れ条件 R3-1: effort high で始めたセッションを VS Code の会話の画面で開くと、effort が high と出る。

### 分けたタスク

### 決まっていない問い

1. デスクトップアプリで始めたチームの会話を、VS Code のチームの一覧で押したときに、どちらのアプリで開くか(利用者に聞いている)。

## 設計

### 調べて分かったこと

1. VS Code のチームの一覧は、デスクトップアプリの会話も、押すと `vscode://anthropic.claude-code/open?session=<sessionId>` で VS Code の会話の画面に開く(`claude/vscode-team-list/extension.js` の `OPEN_URI`)。
2. VS Code の Claude の拡張機能(2.1.353)は、ほかのプロセスが動かしている会話を開くと、「This session is still open somewhere else. Using it in two places at once can mix up its messages.」と出し、「Open here anyway」を押すと、2つ目のプロセスで動かす(配布物の `webview/index.js`・`extension.js` を 2026-12-21 に読んだ)。
3. デスクトップアプリは、利用者を待っている会話のプロセスも止めずに持ち続ける。2026-12-21 に `claude agents --json` で、LogiFee の PL・3652 SE・3649 SE・company-sites SE が、それぞれ2つのプロセスで動いていた。
4. 3652 SE の会話の記録では、同じ親の行から、デスクトップアプリ(`entrypoint` が `claude-desktop`)と VS Code(`claude-vscode`)が別々に書き足し、会話が2つに分かれていた。デスクトップアプリは VS Code が書いた所を出したが、VS Code はデスクトップアプリが後で書いた所を出さなかった。
5. Claude Code は、送ったセッションと受けるセッションの権限モードの区分(バイパスか、確かめるモードか)が違うと、受ける側でメッセージを保留し、デスクトップアプリでは確かめる手段が無いので期限切れになる。設定 `crossSessionInbound` で変えられる(拡張機能の `claude-code-settings.schema.json`)。デスクトップアプリの会話は `bypassPermissions`、VS Code で開いた会話は Auto で動いていた。
6. デスクトップアプリは、会話ごとの effort と権限モードを、保存ファイル(`claude-code-sessions/<アカウント>/<組織>/local_<id>.json` の `effort`・`permissionMode`)に持つ。`vscode://anthropic.claude-code/open` が受け取るのは `session`・`prompt`・`windowId` だけで、effort と権限モードは渡せない。VS Code の拡張機能は、effort を Claude Code のユーザーの設定 `effortLevel` に保存し、この PC の `~/.claude/settings.json` には `effortLevel` が無い。
7. VS Code で始めるチーム(PL の `vscode.md`)は、子セッションを `--effort high --permission-mode auto` で始めるので、VS Code の Auto と権限モードの区分が合う。

## 実装

## レビュー
