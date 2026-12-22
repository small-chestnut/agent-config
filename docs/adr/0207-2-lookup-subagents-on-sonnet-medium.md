# 0207-2 task-team の役割が、探す・読む・調べるために呼ぶサブエージェントは、Sonnet の medium で動かす

状態: 提案
日付: 2026-12-22
対象: task-team
決定者: Claude

## 前提

- サブエージェントは、モデルも effort も指定しなければ、親と同じモデルと effort で動く。Explore は、定額のプランでは Opus で動く。`web-fetch` と `claude-code-guide` は、定義で Haiku に決まっている(https://code.claude.com/docs/en/sub-agents ・ https://code.claude.com/docs/en/model-config)。
- Agent の引数 `effort` は、利用者か skill などの指示があるときだけ指定するよう、道具の説明に書いてある。
- Artificial Analysis の Intelligence Index v5.1 で、Sonnet 5.6 の medium は 49・1タスク $0.74・3.4分、Opus 5.6 の high は 61・$2.20・5.7分(2026-12-22 に読んだ)。

## 決めたこと

task-team の役割は、探す・読む・調べるだけのサブエージェントを Sonnet の medium で呼び、レビューをするサブエージェントは、モデルと effort を指定せずに、親と同じもので呼ぶ(詳しい文は skill `task-team`)。

## 捨てた案

1. レビューをするサブエージェントも Sonnet の medium にする: SE が1人で進めるタスクでは QA の代わりで(ADR 0193-4)、見逃しは既定のブランチに入る。
2. 環境変数 `CLAUDE_CODE_SUBAGENT_MODEL` で決める: Explore と Plan には効かず、レビューをするサブエージェントには効く。利用者の設定に置くものなので、このプラグインでは配れない。
3. `web-fetch` と `claude-code-guide` も Sonnet にする: Haiku より単価が高い。
4. task-team の外の会話のサブエージェントも同じにする: 頼まれたのは task-team の役割の分け方で、範囲を越える。

## 理由

1. 利用者は、サブエージェントなら Sonnet の medium という案を出し、上の範囲に「分け方もそれでよさそう」と同意した(2026-12-22)。
2. 公式の手引きは、範囲のはっきりした軽い作業に Sonnet を勧めている(https://code.claude.com/docs/en/model-config)。調べるだけのサブエージェントの結果は、呼んだ役割が使う前に確かめられる。
