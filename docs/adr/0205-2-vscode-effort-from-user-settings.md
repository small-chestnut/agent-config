# 0205-2 VS Code で開いた会話の effort は、Claude Code のユーザーの設定 `effortLevel` を high にして保つ

状態: 置き換え済み(0205-4)
日付: 2026-12-21
対象: 全体
決定者: Claude

## 前提

1. VS Code の Claude の拡張機能 2.1.353 は、会話を開くとき CLI に effort を渡さず、会話ごとの effort を覚えない。利用者が effort を変えると、Claude Code のユーザーの設定の `effortLevel` に書く(2026-12-21 に配布物を読んだ)。
2. `vscode://anthropic.claude-code/open` が受け取るのは `session`・`prompt`・`windowId` だけで、effort は渡せない。
3. task-team の役割は、どれも effort high で動かす(ADR 0071-2)。
4. この利用者の PC では、プラグイン reo-config のフックが、セッションを始めるたびに Claude Code のユーザーの設定を reo-config の `user-settings.json` で書き直すので、`effortLevel` はそこに置く(2026-12-21 に確かめた)。

## 決めたこと

VS Code でチームの会話を開いても high で動くよう、Claude Code のユーザーの設定 `effortLevel` を high にする。

## 捨てた案

1. 開くときに会話ごとの effort を渡す: 渡す手段が無い(前提1・2)。
2. VS Code の設定 `claudeCode.environmentVariables` で `CLAUDE_CODE_EFFORT_LEVEL` を渡す: 利用者が会話の画面で effort を変えても、環境変数が勝って変わらなくなる。

## 理由

1. 前提1から、VS Code で開いた会話の effort を決めるのは `effortLevel` だけ。
2. `effortLevel` は、チームの一覧で開くチームの外の会話とターミナルの Claude Code にも効き、medium で始めた会話も high で動くが、task-team の役割を high で動かす決め(前提3)と合い、会話の画面で変えれば利用者がいつでも戻せる。
