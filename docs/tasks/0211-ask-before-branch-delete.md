# 0211-ask-before-branch-delete 未マージの作業ブランチも、止めずに消せるようにする

ステータス: 設計レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: 書き方の違う force push を、残るフックで止めるか、通すかを選ぶ [0211-ask-before-branch-delete SE](#local_822a25ec-1f1c-4bc5-9e0b-6a2632863d7f)
- [x] 1. やり方を決める(完了条件: 未マージの作業ブランチを消すときに何が起きるかを、利用者が決めている)
- [ ] 2. 未マージの作業ブランチが、止められず、許可も聞かれずに消せる(依存: 1)(完了条件: 受け入れ条件 R1-1・R1-2・R2-1 に合う)

## ゴール

要らないと確かめた未マージの作業ブランチを、利用者がコマンドを打たず、許可も聞かれずに片付けられる。

範囲外: ほかのフックの見直し。

## 要件

### R1 リモートの履歴を消す push を止めるフックを外す

- 要件: フック `block_history_erasing_push.py` を外し、未マージの作業ブランチを消す push を、止めず、許可も聞かずに通す。見誤って消したコミットが戻せなくなりうることと、`git push origin +main` の書き方の force push が通るようになることは、受け入れる。
- 決定者: 利用者
- なぜ: 要らないと確かめたブランチでも止められ、毎回自分でコマンドを打つのがうっとうしい。git の操作は、もう好きにやらせてもいい。
- 受け入れ条件 R1-1: 未マージの作業ブランチを消す `git push origin --delete <ブランチ>` が、このプラグインのフックに止められず、許可も聞かれない。
- 受け入れ条件 R1-2: `git push --force`・`git push -f` は、今と同じく止まり、`git push --force-with-lease` は、今と同じく利用者に聞く。

### R2 delete-branch も、未マージの作業ブランチを消す

- 要件: `task_git.py` の `delete-branch` は、マージしていない作業ブランチも、ローカルとリモートから消し、既定のブランチに無いコミットがあれば、その id と題を出力に書く。
- 決定者: 消すことは利用者、コミットを出力に書くことは Claude
- なぜ: 同じ考え方にそろえる。コミットを出力に書くのは、消えたものが Claude の報告から分かり、id があれば、git の掃除で消えるまでは戻せるから。
- 受け入れ条件 R2-1: 未マージの作業ブランチに `delete-branch` を使うと、ローカルとリモートの両方から消え、消えたコミットの id と題が標準出力に出る。

### 決まっていない問い

- 残るフックが見ない書き方の force push(`git -C <フォルダ> push --force`・`git push origin x --force-with-lease` など)を、残るフックで止める・聞くか、通すか。

## 設計

### ADR

- [0211-1](../adr/0211-1-stop-blocking-unmerged-branch-delete.md)(提案)

### 置くファイルと名前・データ

- 消す: `claude/hooks/block_history_erasing_push.py`、`tests/test_block_history_erasing_push.py`、`tests/medium_test_block_history_erasing_push.py`(R1)。仕様 `docs/specs/block_history_erasing_push.py.md` は消した。
- `claude/hooks/hooks.json`: PreToolUse の `Bash|PowerShell` の中の、`block_history_erasing_push.py` を動かす1件を消し、`block_new_branch_worktree.py` の1件は残す(R1)。
- `claude/hooks/git_command_args.py`: このフックだけが使っていた `moves_folder` と `git_options` を消す。`FOLDER_COMMANDS` は `push_after_ticket_commit.py` が使うので残す(R1)。
- `README.md` の「取り返しのつかない操作を止める」の表: 「リモートの履歴を消す push…を止める」の行を消し、1行目の文を「フォルダごとの削除・`git reset --hard`・強制 push などを止める」にする(R1)。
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

1. 上のファイルを、テストを先に直してから変える(R1・R2)。
2. `block_history_erasing_push`・`moves_folder`・`git_options` をリポジトリ全体で探し、`docs/adr` と `docs/tasks` のほかに残っていないことを確かめる(R1)。
3. R1-1 の確かめ: `hooks.json` の PreToolUse のうち、Bash に当たるフックの全部に、`git push origin --delete feature` の入力(`tool_name` は `Bash`)を標準入力で渡し、どれも終了コード 0 で、何も出さないことを見る。push は走らせない。
4. R1-2 の確かめ: 同じ渡し方で、`git push --force` と `git push -f` は `deny`、`git push --force-with-lease` は `ask` が返ることを見る。
5. small と medium の全部と lint を走らせる。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| マージしていない作業ブランチも、ローカルとリモートから消し、消えたコミットの id と題を出す | medium | R2-1 |
| delete-branch に既定のブランチを渡すと、何も消さずに済まなかったとする | small | R2-1 |
| reopen-task は、リモートの前の作業ブランチがマージ済みでなければ消さない | small | R2-1 |
| 今ある「マージした作業ブランチをローカルとリモートから消す」に、消えたコミットの行を出さないことを足す | medium | R2-1 |
| 今ある `test_block_irreversible_operations.py` の「止める例」に、PowerShell の `Get-ChildItem C:\x\; git push --force origin main` を足す(パスの末尾の `\` の読み取り。消すテストから移す) | small | R1-2 |
| 今ある `test_block_new_branch_worktree.py` の「新しいブランチを作るworktree_addは止めて…」に、`2>&1 git worktree add ../wt` と `git worktree add ../wt>log` を足す(リダイレクトの読み取り。消すテストから移す) | small | R1 |
| 消す: `test_block_history_erasing_push.py` と `medium_test_block_history_erasing_push.py` の全部 | - | R1-1 |
| 消す: リモートの作業ブランチは既定のブランチにマージ済みのときだけ消す | - | R2-1 |
| 消す: マージしていないリモートのブランチは消さない | - | R2-1 |

## 実装

## レビュー

- [ ] R1-2・ADR 0211-1 の前提2: 「今と同じく止まり、今と同じく聞く」が、設計どおりに作ると成り立たない。残る `block_irreversible_operations.py` の規則は `git push --force` のように続けて書いた形しか見ないので、今は聞いている `git push origin main --force-with-lease` と、今は止めている `git -C <フォルダ> push --force`・`git push -fu origin x`・`git push --force>log`・`2>/dev/null git push --force` が、何も言わずに通る(両方のフックの判定の関数に同じコマンドを渡して比べた)。利用者が受け入れたと要件に書いてあるのは、未マージのブランチの削除と `git push origin +main` の書き方だけ。安全の原則に関わるので、残るフックで止める・聞くか、通ることを受け入れて R1-2 と前提2 を直すかは、利用者が決める。
- [ ] Nit: テスト一覧に、コミットの一覧を読めなければ何も消さないことと、片方だけ消せなかったときに、残った場所にあるコミットを消えたと書かないことのテストが無い。どちらも、後の変更で壊れると、消えたコミットの報告が誤るか欠ける。
