# 0147-1 agent-config のテストのコマンドは、unittest をそのまま実行し、変えた行のカバレッジを調べない

状態: 採用
日付: 2026-12-08
対象: 全体
置き換える: 0141-1 の、テストのコマンドで coverage と diff-cover を使い、main との差分の行のカバレッジを調べる所

## 前提

1. 全体の CLAUDE.md は、変えた行のカバレッジを調べさせない(ADR 0145-2)。
2. `scripts/run_tests.py` は、coverage の下で unittest を動かし、diff-cover で調べるためにある。それを除くと、引数をそのまま unittest に渡し、引数が無ければ `discover -s tests` を渡すことしか残らない(2026-12-08)。

## 決めたこと

テストのコマンドを `python -m unittest` に戻し、`scripts/run_tests.py` と、coverage・diff-cover の設定と依存を消す。lint のコマンド(ruff・jscpd)は変えない(詳しい文はリポジトリ直下の CLAUDE.md と `docs/specs/test.yml.md`)。

## 捨てた案

1. `scripts/run_tests.py` を残し、coverage と diff-cover の所だけを消す: 残るのは、引数を unittest に渡すことと既定の引数だけで、`python -m unittest` と同じことをするものが2つになる。
2. カバレッジを測り、しきい値を置かずに割合を知らせるだけにする: ADR 0145-2 の捨てた案3と同じ。割合を読ませても残すテストの決め方は変わらず、読む量と、測る仕組みを保つ手間だけが残る。
3. 検査を残す: ADR 0145-2 の捨てた案1のぶつかり(書き換えの確かめにだけ要るテストを確かめた後に消すと、検査が失敗する)が、agent-config のコードを書き換えるたびに起きる。

## 理由

1. ADR 0141-1 がこの検査を入れた理由は、全体の CLAUDE.md が求めること(0141-1 の理由1)で、ADR 0145-2 でその求めが無くなった。この決定は、利用者に聞かずに、0145-2(利用者が検査を規則から「外す」と決めた)から導いた。
2. `python -m unittest` は、タスク 0141 の前のテストのコマンドで、ADR 0072-1 の small と medium の分け方(`discover -s tests` と `-p "*test_*.py"`)がそのまま使える(ADR 0072-1 の理由1・2)。テストのファイルの多くは、実行の説明を今もこの形で書いている(2026-12-08 に 24 のファイルのうち 20)。
3. GitHub Actions で履歴を全部取ってきていたのは、テストのコマンドが main との差分の行を比べるため(タスク 0141 の `docs/specs/test.yml.md`)。比べなくなれば、actions/checkout の既定(最後のコミットだけ。https://github.com/actions/checkout の `fetch-depth`)で足りる。lint と、ほかのテストは、リポジトリの履歴を読まない(テストで履歴が要るものは、一時フォルダに自分でリポジトリを作る)。
