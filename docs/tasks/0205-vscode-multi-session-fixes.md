# 0205-vscode-multi-session-fixes VS Code でマルチセッションがうまく動かない所を直す

ステータス: 設計中
PC: Reo-Desktop

## 進捗

- 利用者待ち: チームの会話の権限モードを、Auto とバイパスのどちらに揃えるか [0205-vscode-multi-session-fixes SE](#local_52be1af2-9421-4feb-b193-a7542b6bc97d)
- [/] 1. やり方を決める(完了条件: 3つの不具合の直し方が設計の節に書いてある)

## ゴール

VS Code で task-team を動かすとき、セッションの会話がデスクトップアプリと同じになり、役割の間のメッセージが届き、開いたセッションの effort が変わらないようにする。

範囲外: VS Code の Claude の拡張機能とデスクトップアプリそのものの作り。

## 要件

### R1 どちらのアプリで話しても、同じ会話が続く

- 要件: どちらのアプリで始めたチームの会話も、デスクトップアプリと VS Code のどちらでも話せ、話すアプリには、もう片方のアプリで進んだ所までが出る。
- 決定者: 利用者
- なぜ: 利用者が「セッションが同期されない」と言い、同じ会話を「どちらでも話しうる」と言った。
- 受け入れ条件 R1-1: デスクトップアプリで話した後に、VS Code のチームの一覧でその会話を押すと、VS Code の会話の画面に、デスクトップアプリで話した所までが出る。
- 受け入れ条件 R1-2: VS Code で話した後に、デスクトップアプリでその会話を開くと、VS Code で話した所までが出る。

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

1. チームの会話の権限モードを、デスクトップアプリと VS Code で、Auto とバイパスのどちらに揃えるか(利用者に聞いている)。

## 設計

### 調べて分かったこと

1. VS Code のチームの一覧は、デスクトップアプリの会話も、押すと `vscode://anthropic.claude-code/open?session=<sessionId>` で VS Code の会話の画面に開く(`claude/vscode-team-list/extension.js` の `OPEN_URI`)。
2. VS Code の Claude の拡張機能(2.1.353)は、ほかのプロセスが動かしている会話を開くと、「This session is still open somewhere else. Using it in two places at once can mix up its messages.」と出し、「Open here anyway」を押すと、2つ目のプロセスで動かす(配布物の `webview/index.js`・`extension.js` を 2026-12-21 に読んだ)。
3. デスクトップアプリは、利用者を待っている会話のプロセスも止めずに持ち続ける。2026-12-21 に `claude agents --json` で、LogiFee の PL・3652 SE・3649 SE・company-sites SE が、それぞれ2つのプロセスで動いていた。
4. 3652 SE の会話の記録では、同じ親の行から、デスクトップアプリ(`entrypoint` が `claude-desktop`)と VS Code(`claude-vscode`)が別々に書き足し、会話が2つに分かれていた。デスクトップアプリは VS Code が書いた所を出したが、VS Code はデスクトップアプリが後で書いた所を出さなかった。
5. Claude Code は、送ったセッションと受けるセッションの権限モードの区分(バイパスか、確かめるモードか)が違うと、受ける側でメッセージを保留し、デスクトップアプリでは確かめる手段が無いので期限切れになる。設定 `crossSessionInbound` で変えられる(拡張機能の `claude-code-settings.schema.json`)。デスクトップアプリの会話は `bypassPermissions`、VS Code で開いた会話は Auto で動いていた。
6. デスクトップアプリは、会話ごとの effort と権限モードを、保存ファイル(`claude-code-sessions/<アカウント>/<組織>/local_<id>.json` の `effort`・`permissionMode`)に持つ。`vscode://anthropic.claude-code/open` が受け取るのは `session`・`prompt`・`windowId` だけで、effort と権限モードは渡せない。VS Code の拡張機能は、effort を Claude Code のユーザーの設定 `effortLevel` に保存し、この PC の `~/.claude/settings.json` には `effortLevel` が無い。
7. VS Code の拡張機能は、この PC のほかのプロセスが動かしている会話に、Remote Control でつなぐことを断る(「That session is open in another Claude process on this computer」)。1つのプロセスを2つのアプリから操る公式の手段は無い。
8. デスクトップアプリは、VS Code が書き足した後に利用者が話すと、VS Code が書いた最後の行から続けた(4の記録で、デスクトップアプリの次の行の親が VS Code の行)。VS Code は、開いた後に記録に書き足されても、会話の画面を読み直さない。
9. VS Code で始めるチーム(PL の `vscode.md`)は、子セッションを `--effort high --permission-mode auto` で始めるので、VS Code の Auto と権限モードの区分が合う。

## 実装

## レビュー
