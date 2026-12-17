# 0152-1 agent-config の概要(何がしたいかと、今ある機能の一覧)は、README の冒頭に置く

状態: 採用
日付: 2026-12-10
対象: 全体
置き換える: 0097-1 の、機能の一覧を `docs/概要.md` に置く所(agent-config のリポジトリだけ)

## 前提

1. agent-config に `docs/概要.md` は無く、リポジトリ直下の CLAUDE.md は、目的と構成の場所として README を指している。
2. README は、ほかのリポジトリでは読み込まれない。

## 決めたこと

agent-config の概要(何がしたいかと、今ある機能の一覧)は README の冒頭に置き、一覧と、実際にある skill・登録したフックとの食い違いを、テストで止める。

## 捨てた案

1. `docs/概要.md` を作る(ほかのリポジトリと同じ形): 目的と構成は README にあるので、同じ説明が2か所にできる。`docs/概要.md` に置くのは、誰が使うかと1モジュール1行の一覧だけなので(ADR 0097-1)、何がしたいかは README と行き来して読むことになる。
2. 一覧を、skill の description とフックの仕様から、スクリプトで作る: description は、Claude が skill を呼ぶ場面を選ぶための文で、初めて読む人に何ができるかを伝える文ではない。
3. テストを置かず、skill やフックを足す人が README を直す: README には、2026-11-01 に消した Codex の設定のサンドボックスが、12-10 まで、今ある安全設定として残っていた。

## 理由

1. 利用者しか知らない事情: 概要は、ほかの人やほかの AI への説明・自分でのつかみ直し・agent-config を渡した人の機能の確認の、どれにも使う(2026-12-10)。
2. README は、GitHub でリポジトリを開いた人が最初に見る文書で、何をするものか・なぜ役に立つかを書く所(https://docs.github.com/ja/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)。
3. 概要の文だけを読ませた新しいセッション(`claude-opus-5-5`)は、2つとも、何がしたいかと、機能の5つの分けを答えた(2026-12-10)。
