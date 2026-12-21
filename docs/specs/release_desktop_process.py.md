# release_desktop_process.py

## 振る舞い

- `python release_desktop_process.py` で、VS Code で話した会話の、デスクトップアプリ側の利用者を待っているプロセスを止め、止めた pid を JSON の配列にして標準出力に1行で出す(UTF-8)。止めるものが無ければ `[]`。(ADR 0205-5)
- `claude agents --json` の行を sessionId でまとめ、次の全部に当たる行のプロセスを止める。
  - 同じ sessionId に、親のプロセスが VS Code(実行ファイルの名前が `Code.exe`・`code`・`Code Helper` で始まるもの)の行がある。
  - その行の親のプロセスが、デスクトップアプリ(実行ファイルのパスに `\WindowsApps\Claude_` か `\AnthropicClaude\` か `/Claude.app/` を含むもの)。
  - その行の `status` が `idle`。
  - 会話の記録 `<projects>/*/<sessionId>.jsonl` の最後の会話の行(`type` が `user` か `assistant`)の `entrypoint` が `claude-vscode`。
  - その行の `startedAt` が、その最後の会話の行の `timestamp` より前(止めた後にデスクトップアプリが始め直したプロセスは止めない)。
  - そのプロセスが、`conhost.exe`(Windows がコンソールのプログラムにいつも付けるもの)のほかに、子のプロセスを持たない(バックグラウンドのシェル・Monitor などを動かしているプロセスは止めない)。
- `claude agents --json`・親のプロセス・記録を読めないか、30 秒で終わらないときは、何も止めずに `[]` を出し、終了コード 0 で終わる。止められなかったプロセスは、出力に入れない。
- チームの一覧の拡張機能は、一覧を読み直すたびに、これを動かす。
