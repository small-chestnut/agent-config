# 0207-3 VS Code で開いたチームの会話は、プラグインの mod が、役割に決めた effort で動かす

状態: 提案
日付: 2026-12-22
対象: keep_role_effort_in_vscode.ts・task-team-lead
置き換える: 0205-4
決定者: 利用者

## 前提

1. VS Code の拡張機能 2.1.353 は、会話を開くとき CLI に effort を渡さない(ADR 0205-2 の前提1・2)。`--effort low` で始めた会話も、引数なしで再開すると、設定かモデルの既定の effort で動く(2.1.354 で 2026-12-22 に確かめた)。
2. ユーザーの設定 `modelSettings` の effort は、モデルごとに1つ。PL・SE・QA と PG は同じ Opus で、effort が違う(ADR 0207-1)。モデルの版ごとに行が要り、この利用者の PC には `claude-opus-5-6` の行が無く、Opus 5.6 の会話は既定の medium で動く(2.1.354 で 2026-12-22 に確かめた)。
3. mod(プラグインの hooks module)のイベント `turn.step` は、応答ごとに API へ送る effort を差し替えられる(Claude Code 2.1.354 の skill `plugin-authoring` の型の定義 `TurnStepInput`)。mod は VS Code の拡張機能の会話でも動く(https://code.claude.com/docs/en/plugins/mods/overview)。
4. 環境変数 `CLAUDE_CODE_ENTRYPOINT` を `claude-vscode` にして再開した会話で、skill `task-team-pg` を読んだ会話は low、`task-team-qa` を読んだ会話は high で API に送られた(2.1.354 で 2026-12-22 に確かめた。VS Code の画面ではまだ確かめていない)。

## 決めたこと

VS Code で開いた会話では、mod が、会話の記録で最後に読んだ役割の skill から役割を見分け、その役割に決めた effort で API に送る。利用者が VS Code の画面で effort を選び直しても、変えない。

## 捨てた案

1. PG が high で動くのを受け入れる: 利用者は、Opus の low を使う価値が出てきたので、なんとかしたいと考えた。
2. effort を書いたエージェント定義を作り、`claude --agent` で PG を始める: 会話の本体には、定義の effort が効かなかった(2.1.354 で 2026-12-22 に確かめた)。
3. skill の `effort` に書く: 効くのは、skill を読んだターンだけ(https://code.claude.com/docs/en/skills)。
4. VS Code の設定 `claudeCode.claudeProcessWrapper` に、`--effort` を足すプログラムを置く: 会話が始まる権限モードが変わり、ターミナルを読む道具が使えなくなる(https://code.claude.com/docs/en/vs-code-settings)。
5. 環境変数 `CLAUDE_CODE_EFFORT_LEVEL` を設定に書く: 全部の会話に効き、役割で分けられない。
6. `modelSettings` に Opus 5.6 の行を足す: 役割で分けられず、版が上がるたびに直すことになる。
7. 会話を開いたときと違う effort を利用者が選んだら、選んだ effort で動かす: mod には、開いたときと同じ effort を選んだときと、最初の一言の前に選んだときが分からず、効くときと効かないときができる。

## 理由

1. 利用者しか知らない事情: 5.6 で Opus が改善され、low を使う価値がだいぶ出てきた。モデルを見直すこと自体をあまりやりたくなく、VS Code の画面の effort は無視すればよいと覚える方が楽(2026-12-22)。
2. 役割で決めるので、モデルの版が上がっても直さずに済み、チームのためにユーザーの設定を確かめる手順も要らなくなる。
3. デスクトップアプリとターミナルの会話は、開始したときの effort を保つので、VS Code の会話だけに効かせる。
