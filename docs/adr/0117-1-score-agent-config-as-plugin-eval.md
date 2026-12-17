# 0117-1 agent-config は、リポジトリの根を plugin にして `claude plugin eval` で採点し、全体の CLAUDE.md と `paths` の無い rules は SessionStart フックで渡す

状態: 置き換え済み(0140-1)
日付: 2026-12-03
対象: 全体

## 決めたこと

リポジトリの根に `.claude-plugin/plugin.json` を置き、skill は `claude/skills/` を指し、全体の CLAUDE.md と `paths` の無い rules を SessionStart フックの標準出力で Claude に渡して、`claude plugin eval` で agent-config ありとなしを採点する。

## 捨てた案

1. 評価ケースを走らせて点を集める仕組みを自作する: 既にある `claude plugin eval` が、評価ケースを走らせ、ありとなしの差まで出す(車輪の再発明)。
2. `/doctor prompt-audit` で見直す: 古い書き方を探す手順で、作業させた結果に点を付けない。
3. 採点のためだけの plugin のフォルダを別に作り、`claude/` を写す: 写しが元と食い違う。
4. `claude/` を plugin の根にする: install が配る `claude/` に、`.claude-plugin/` と評価ケースが混ざる。
5. `paths` のある rules も SessionStart で渡す: 合うファイルを読んだときだけ読まれる rules が毎回読まれ、本物と違う。
6. `paths` のある rules を、ファイルを読んだときのフックで渡して真似る: 仕組みが増える。真似るのは、採点で要ると分かってからにする。
7. agent-config のフックも plugin に入れる: フックはプロンプトでなく、自動の書き換えの対象でもない(0117 の分けたタスク1 の R4)。シェルを使うフックは、Windows では採点で走らない。

## 理由

1. plugin の根の CLAUDE.md は Claude に読まれない。SessionStart フックの標準出力は Claude のコンテキストに入る(上限 10,000 字。全体の CLAUDE.md と `owner-only.md` で約 4,900 字)(https://code.claude.com/docs/en/plugins/manifest-reference.md・https://code.claude.com/docs/en/hooks.md)。
2. `plugin.json` の `skills` は、既定の `skills/` に足して、plugin の根の中の別のフォルダを指せる。評価ケースのフォルダは `experimental.evals` で決める(https://code.claude.com/docs/en/plugins/manifest-reference.md)。
3. 試しの plugin で、ありの方だけが全体の CLAUDE.md の返答の形(結論・水平線・補足)で答え、ありとなしで点の差(1.0 と 0.5)が出た。
4. 利用者の言葉「「車輪の再発明」であるなら、「既に使われている車輪」を使えば良い」。
