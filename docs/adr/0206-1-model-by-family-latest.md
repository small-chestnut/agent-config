# 0206-1 役割のモデルは、版を書かずに Opus・Sonnet の最新版で指す

状態: 採用
日付: 2026-12-22
対象: task-team-lead・prompt-structure
置き換える: 0067-1・0160-1・0170-2・0174-5 の、モデルを版(`claude-opus-5-5`・`claude-sonnet-5-5`・Opus 5.5)で指した所
決定者: 利用者

## 前提

- `claude` の `--model` は、`opus`・`sonnet`・`fable` を、それぞれの最新のモデルのエイリアスとして受ける(`claude --help`、2026-12-22)。指す版は、入っている `claude` の版で変わり、2.1.354 では `claude-opus-5-6`、2.1.325 では `claude-opus-5-5` だった(2026-12-22 に動かして確かめた)。
- Claude Code のセッションの環境の説明には、その時の最新のモデルの ID が示される(2026-12-22 は `claude-opus-5-6`・`claude-sonnet-5-6`・`claude-haiku-5-5`・`claude-fable-5-2`)。
- `start_session` で開始するセッションのモデルは、開始する側と同じか安いものしか選べない(ADR 0160-1 の前提)。

## 決めたこと

task-team の手順と、規則の1行を読ませるスクリプトは、モデルを版で書かずに、Opus・Sonnet の最新版で指す(詳しい文は skill `task-team-lead`)。

## 捨てた案

1. 書いてある版を、今の最新(`claude-opus-5-6`・`claude-sonnet-5-6`)に書き換える: 次の版が出るたびに、同じく古い版を使えと読まれる。
2. 手順にも、エイリアスの `opus`・`sonnet` を書く: `start_session` は受けるが(2026-12-18 に `haiku` で開始したセッションは `claude-haiku-5-5` で動いた)、QA を替える `set_session_model` は、アプリで選べるモデルの ID だけを受け(道具の説明)、PL のモデルを確かめる `get_session` も ID を返す。「最新の Opus」と書けば、どの道具でも使える。

## 理由

1. 利用者しか知らない事情: 書いてある版は「あくまで手持ちのモデルのコスパ最適だから、単純に古いモデルを使う必要はねえな」(2026-12-22)。
2. 版を書いたため、`claude-opus-5-6` で動く PL が、手順どおりにチームを `claude-opus-5-5` と `claude-sonnet-5-5` で開始すると読んだ(2026-12-22、parlo の PL)。
