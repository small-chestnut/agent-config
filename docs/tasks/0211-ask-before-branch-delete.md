# 0211-ask-before-branch-delete 未マージの作業ブランチも、止めずに消せるようにする

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 未マージの作業ブランチを消すときに何が起きるかを、利用者が決めている)
- [x] 2. 未マージの作業ブランチが、止められず、許可も聞かれずに消せる(依存: 1)(完了条件: 受け入れ条件 R1-1・R2-1・R3-1・R3-2 に合う)

## ゴール

要らないと確かめた未マージの作業ブランチを、利用者がコマンドを打たず、許可も聞かれずに片付けられる。

範囲外: ほかのフックの見直し。

## 要件

### R1 未マージの作業ブランチを消す push を、止めず、聞かない

- 要件: フック `block_history_erasing_push.py` を外し、未マージの作業ブランチを消す push を、止めず、許可も聞かずに通す。見誤って消したコミットが戻せなくなりうることは、受け入れる。
- 決定者: 利用者
- なぜ: 要らないと確かめたブランチでも止められ、毎回自分でコマンドを打つのがうっとうしい。git の操作は、もう好きにやらせてもいいという気持ちがある。
- 受け入れ条件 R1-1: 未マージの作業ブランチを消す `git push origin --delete <ブランチ>` が、このプラグインのフックに止められず、許可も聞かれない。

### R2 delete-branch も、未マージの作業ブランチを消す

- 要件: `task_git.py` の `delete-branch` は、マージしていない作業ブランチも、ローカルとリモートから消し、既定のブランチに無いコミットがあれば、その id と題を出力に書く。
- 決定者: 消すことは利用者、コミットを出力に書くことは Claude
- なぜ: 同じ考え方にそろえる。コミットを出力に書くのは、消えたものが Claude の報告から分かり、id があれば、git の掃除で消えるまでは戻せるから。
- 受け入れ条件 R2-1: 未マージの作業ブランチに `delete-branch` を使うと、ローカルとリモートの両方から消え、消えたコミットの id と題が標準出力に出る。

### R3 force push は、書き方に関わらず、今と同じく止めるか聞く

- 要件: フックを外した後も、force push は、書き方に関わらず、今と同じく止め、`--force-with-lease` は、今と同じく利用者に聞く。
- 決定者: 利用者
- なぜ: 依頼に「force push: 今と同じく止める」とあり、設計レビューで、フックを外すだけでは書き方の違う force push が通ると分かったので、止めると決めた。
- 受け入れ条件 R3-1: `git push origin main --force`・`git -C repo push --force`・`git push -fu origin x`・`git push --force>log`・`2>/dev/null git push --force`・`git push origin +main`・`git push --mirror`・`git push --prune origin` が、どれも止まる。
- 受け入れ条件 R3-2: `git push --force-with-lease origin x` と `git push origin x --force-with-lease` が、どちらも利用者に聞かれる。

### 決まっていない問い

なし

## 設計

### ADR

- [0211-1](../adr/0211-1-block-only-force-push.md)(採用)

### 置くファイルと名前・データ

- 消す: `claude/hooks/block_history_erasing_push.py`、`tests/test_block_history_erasing_push.py`、`tests/medium_test_block_history_erasing_push.py`(R1)。仕様 `docs/specs/block_history_erasing_push.py.md` は消した。
- `claude/hooks/hooks.json`: PreToolUse の `Bash|PowerShell` の中の、`block_history_erasing_push.py` を動かす1件を消し、`block_new_branch_worktree.py` の1件は残す(R1)。
- `claude/hooks/git_command_args.py`: このフックだけが使っていた `moves_folder` と `git_options` を消す。`FOLDER_COMMANDS` は `push_after_ticket_commit.py` が使うので残す(R1)。
- `claude/hooks/block_irreversible_operations.py`(R3。振る舞いは仕様 `docs/specs/block_irreversible_operations.py.md` の `git push` の行):
  - `DENY` と `ASK` の `git push` の18個を消し、`git push` を引数で見る判定を足す。引数は `git_command_args.py` の `git_args` で読む。
  - 判定の元にするのは、消すフックの `push_args`・`erasing_arg` と、`judge` の中の `LEASE` の見方。`erasing_arg` は、短いフラグを f だけで見るように変え、d では止めない(R1)。
  - 止める判定と聞く判定の両方に当たれば止めるのは、今のまま。1つのコマンドの中の `git push` と、ほかの規則の間でも同じ。
  - 決めた理由を付ける所: 足す判定の docstring に(ADR 0211-1)。冒頭の docstring も、足した判定に合わせる。
  - 理由の文は、AI か利用者が読む文字列なので、一字一句このまま入れる。`{arg}` は当たった引数:

```
リモートの履歴を消す push なので止めた(当たった引数: {arg})。履歴の書き換えを頼まれたら `--force-with-lease` を使う。
リモートの履歴を書き換える push なので、利用者に確かめる(当たった引数: {arg})。
```

- `README.md` の「取り返しのつかない操作を止める」の表: 「リモートの履歴を消す push…を止める」の行の文を「リモートの履歴を消す push(強制 push など)を止める」に、リンクを `block_irreversible_operations.py` にする(R1・R3)。
- `claude/skills/task-team-se/task_git.py`(R2。振る舞いは仕様 `docs/specs/task_git.py.md` の `delete-branch` と `reopen-task` の節):
  - 読む所: `push`・`Repo`・`delete_work_branch`・`delete_branch`・`reopen_task`。
  - `delete_branch` は、マージ済みかを見ずに消し、消えたコミットを出力に書く。`reopen_task` は、今と同じく、マージ済みのときだけ消す。`push` のほかから push を打たず、強制の push の引数を作らない(ADR 0179-1)のは、今のまま。
  - 渡したブランチが既定のブランチなら、何も消さずに `Stop` で終える。
  - 消えたコミットは、消した場所(ローカル・リモート)の先端からたどれて、`<リモート>/<既定のブランチ>` からも、消せずに残った場所の先端からもたどれないもの。一覧は、消す前に `git log --format="%h %s"` で読み、読めなければ何も消さずに `Stop` で終える。
  - 決めた理由を付ける所: `delete_branch` の docstring に(ADR 0211-1)。
  - 出力の文は、AI が読む文字列なので、一字一句このまま入れる。1件も無ければ、この行も出さない:

```
既定のブランチに無いまま消えたコミット(利用者への報告に、id と題を書く):
<短い id> <題>
```

### 手順

1. 上のファイルを、テストを先に直してから変える(R1・R2・R3)。
2. `block_history_erasing_push`・`moves_folder`・`git_options` をリポジトリ全体で探し、`docs/adr` と `docs/tasks` のほかに残っていないことを確かめる(R1)。
3. R1-1 の確かめ: `hooks.json` の PreToolUse のうち、Bash に当たるフックの全部に、`git push origin --delete feature` の入力(`tool_name` は `Bash`)を標準入力で渡し、どれも終了コード 0 で、何も出さないことを見る。push は走らせない。
4. R3-1・R3-2 の確かめ: 同じ渡し方で、受け入れ条件のコマンドが、`deny` か `ask` を返すことを見る。
5. small と medium の全部と lint を走らせる。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| マージしていない作業ブランチも、ローカルとリモートから消し、消えたコミットの id と題を出す | medium | R2-1 |
| delete-branch に既定のブランチを渡すと、何も消さずに済まなかったとする | small | R2-1 |
| reopen-task は、リモートの前の作業ブランチがマージ済みでなければ消さない | small | R2-1 |
| delete-branch は、消すブランチのコミットの一覧を読めなければ、何も消さずに済まなかったとする | small | R2-1 |
| delete-branch は、片方だけ消せなかったら、残った場所にあるコミットを、消えたコミットに書かない | small | R2-1 |
| 今ある「マージした作業ブランチをローカルとリモートから消す」に、消えたコミットの行を出さないことを足す | medium | R2-1 |
| 止める例: 書き方の違う force push を、Bash と PowerShell の両方で止め、当たった引数を理由に書く(R3-1 のコマンド全部と、PowerShell の `Get-ChildItem C:\x\; git push --force origin main`) | small | R3-1 |
| 聞く例: `--force-with-lease` は、どの位置でも聞く | small | R3-2 |
| 当たらない例: ふつうの push(`git push -u origin x`・`git push origin main:main`)と、ブランチを消す push(`--delete`・`-d`・`:x`)は、何も出さない | small | R1-1 |
| 消す: 今ある「止める例」「聞く例」の中の `git push` の行(上の3つに含める) | - | R3-1 |
| 今ある `test_block_new_branch_worktree.py` の「新しいブランチを作るworktree_addは止めて…」に、`2>&1 git worktree add ../wt` と `git worktree add ../wt>log` を足す(リダイレクトの読み取り。消すテストから移す) | small | R1 |
| 消す: `test_block_history_erasing_push.py` と `medium_test_block_history_erasing_push.py` の全部 | - | R1-1 |
| 消す: リモートの作業ブランチは既定のブランチにマージ済みのときだけ消す | - | R2-1 |
| 消す: マージしていないリモートのブランチは消さない | - | R2-1 |

## 実装

- small と medium の全部(318件)と `python scripts/lint.py` が通った。
- R1-1: `hooks.json` の PreToolUse のうち Bash に当たるフックの全部に `git push origin --delete feature` を渡し、どれも終了コード 0 で、何も出さなかった。
- R3-1・R3-2: 同じ渡し方で、R3-1 の8つのコマンドは `deny`、R3-2 の2つは `ask` を返した。
- `block_history_erasing_push`・`moves_folder`・`git_options` は、`docs/adr` と `docs/tasks` のほかに残っていない。

## レビュー

- [x] R1-2・ADR 0211-1 の前提2: 「今と同じく止まり、今と同じく聞く」が、設計どおりに作ると成り立たない。残る `block_irreversible_operations.py` の規則は `git push --force` のように続けて書いた形しか見ないので、今は聞いている `git push origin main --force-with-lease` と、今は止めている `git -C <フォルダ> push --force`・`git push -fu origin x`・`git push --force>log`・`2>/dev/null git push --force` が、何も言わずに通る(両方のフックの判定の関数に同じコマンドを渡して比べた)。利用者が受け入れたと要件に書いてあるのは、未マージのブランチの削除と `git push origin +main` の書き方だけ。安全の原則に関わるので、残るフックで止める・聞くか、通ることを受け入れて R1-2 と前提2 を直すかは、利用者が決める。
- [x] Nit: テスト一覧に、コミットの一覧を読めなければ何も消さないことと、片方だけ消せなかったときに、残った場所にあるコミットを消えたと書かないことのテストが無い。どちらも、後の変更で壊れると、消えたコミットの報告が誤るか欠ける。
- 実装: 指摘なし
