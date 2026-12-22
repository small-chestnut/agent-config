# 0205-4 VS Code で開いた会話の effort は、Claude Code のユーザーの設定 `modelSettings` で、task-team の役割のモデルごとに high にして保つ

状態: 置き換え済み(0207-3)
日付: 2026-12-21
対象: 全体
置き換える: 0205-2
決定者: Claude

## 前提

1. VS Code の Claude の拡張機能 2.1.353 は、会話を開くとき CLI に effort を渡さず、会話ごとの effort を覚えない(ADR 0205-2 の前提1・2)。
2. ターミナルの Claude Code 2.1.325 は、ユーザーの設定では、`modelSettings.<モデル>.effortLevel` を先に使い、一番上の `effortLevel` は一部のモデルにしか使わない(配布物を 2026-12-21 に読んだ)。VS Code の拡張機能 2.1.353 が使う同梱の CLI は、中のコードを読めない形で、同じかは確かめられなかったが、設定の定義(`claude-code-settings.schema.json`)には `modelSettings.<モデル>.effortLevel` がある。
3. 一番上の `effortLevel` を high にしても、VS Code で開いた `claude-sonnet-5-5` の PG の会話は、CLI が動き出す前の画面では High と出て、「Open here anyway」を押して CLI が動き出すと Medium になり、ウィンドウを読み直しても同じだった(2026-12-21 に利用者が確かめた)。拡張機能は、動き出す前は設定の `effortLevel` を、動き出した後は CLI が使う effort を出す。
4. task-team の役割のモデルは、`claude-opus-5-5`(PL・SE・QA)と `claude-sonnet-5-5`(PG と、設計レビューをしないときの QA)。
5. この利用者の PC では、Claude Code のユーザーの設定は、プラグイン reo-config の `user-settings.json` で起動のたびに書き直される(ADR 0205-2 の前提4)。

## 決めたこと

VS Code でチームの会話を開いても high で動くよう、Claude Code のユーザーの設定の `modelSettings` で、task-team の役割のモデルごとに `effortLevel` を high にする。

## 捨てた案

1. 一番上の `effortLevel` を high にする(0205-2): 前提3のとおり、Sonnet の会話が high で動かなかった。

## 理由

1. 前提2・3で、Sonnet の会話が Medium になったのは、一番上の値をそのモデルに使わなかったためと見られ、モデルごとの値は、どのモデルにも一番上の値より先に効く。同梱の CLI でもそうかは、利用者と VS Code で開いて確かめる(0205 の手順3)。
2. 役割のモデルを替えたら、`modelSettings` にそのモデルを足す。
