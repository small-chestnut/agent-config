# 0211-1 フックが止める push は force push だけにし、リモートのブランチを消す push は、未マージでも止めない

状態: 採用
日付: 2026-12-24
対象: 全体
置き換える: 0105-3、0179-1 の「リモートのブランチは既定のブランチにマージ済みのときだけ消し」
決定者: 利用者

## 前提

1. フック `block_history_erasing_push.py` は、Claude が要らないと確かめた作業ブランチでも、既定のブランチにマージされていなければ止め、利用者が自分でコマンドを打っていた。2026-12-23 の LogiFee では、残っていたコミットと同じ直しが、別のコミットで既定のブランチに入っていた。
2. フック `block_irreversible_operations.py` の `git push` の規則は、コマンドの文字列に型を当てるので、`git push --force` は止めても、`git -C <フォルダ> push --force`・`git push -fu origin x`・`git push origin +main` は通し、`git push origin x --force-with-lease` は聞かない(2026-12-23 に、フックにコマンドを渡して確かめた)。
3. 既定のブランチを消す push は、GitHub が「refusing to delete the current branch」と断る(公式の文書では見つからず、https://matthew-brett.github.io/pydagogue/gh_delete_master.html による)。
4. どのブランチからもたどれなくなったコミットは、`git gc` が、既定では2週間を過ぎると消す(https://git-scm.com/docs/git-gc の gc.pruneExpire)。

## 決めたこと

フックが止める push は、書き方に関わらず force push(`--mirror`・`--prune` も含む)だけにして、リモートのブランチを消す push は、フックも `task_git.py` の `delete-branch` も、未マージでも止めない(詳しい文は仕様 `docs/specs/block_irreversible_operations.py.md` と `docs/specs/task_git.py.md`)。

## 捨てた案

1. 未マージのときだけ、フックが利用者に許可を聞く: 消すたびに、利用者が読んで押す手間が残る。スクリプトの中で走る git はフックに見えないので、`delete-branch` では聞けない。
2. 消す前に、先端のコミットを指す ref をこの PC のリポジトリに残し、聞かずに消す: 消した後も戻せるが、利用者は、この案の説明を読んだ上で、フックを外す方を選んだ。
3. `block_history_erasing_push.py` を消すだけにし、force push は `block_irreversible_operations.py` の今の規則に任せる: 前提2の書き方の force push が、止まらず、聞かれずに通る。

## 理由

1. 利用者しか知らない事情: 要らないと確かめたブランチでも止められ、毎回自分でコマンドを打つのがうっとうしい。git の操作は、もう好きにやらせてもいいという気持ちがある(2026-12-23)。
2. 未マージのブランチを消せるようにすることは、全体の CLAUDE.md の目的「消したもの・書き換えたものは、いつでも元に戻せる」に反する。見誤って消したコミットが戻せなくなりうることを、利用者は、聞いた上で受け入れた。
3. force push は、ほかの人が push したコミットも上書きして消しうる。利用者が困っていたのはブランチの削除で、force push を止めても、その手間は増えない。利用者は、依頼で「今と同じく止める」と書き、書き方の違う force push も止めると決めた。
4. `delete-branch` は、既定のブランチに無いまま消えたコミットの id と題を出力に書く。何が消えたかが報告から分かり、`git gc` が消すまでは、id から戻せる。
