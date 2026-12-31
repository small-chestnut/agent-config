# 0214-2 作業ツリーの変更を捨てる git の操作は、フックで聞かず、止めない

状態: 提案
日付: 2027-01-01
対象: block_irreversible_operations.py
置き換える: 0190-4 の、`git restore` を聞く所と、`git reset --hard`・`git checkout --` を止める所
決定者: 利用者

## 前提

1. フック `block_irreversible_operations.py` は、`git restore` を利用者に聞き、`git reset --hard` と、Bash の `git checkout -- <パス>` を止める。利用者の PC の `settings.json`(reo-config の `owner/user-settings.json` の写し)にも、同じ規則がある。
2. PowerShell の `git checkout --`・`git stash drop`・`git stash clear` と、どちらのシェルの `--` の無い `git checkout <パス>` も、前から止めていない。
3. `git reset --hard` で外れたコミットは、reflog に残り、`git gc` が消すまで戻せる(https://git-scm.com/docs/git-gc)。コミットしていない変更は戻せない。
4. `git stash` の中身は、同じリポジトリの全部の worktree で共用する(https://git-scm.com/docs/git-worktree)。
5. `git clean` は、`-x` か `-X` を付けると、git に入れていない設定ファイルなど、`.gitignore` に当たるファイルも消す(https://git-scm.com/docs/git-clean)。

## 決めたこと

`git restore`・`git reset --hard`・`git checkout -- <パス>` を、フックと利用者の PC の `settings.json` の規則から外し、`git clean` と、Bash の `git stash drop`・`git stash clear` を止める今の規則は残す。

## 捨てた案

1. `git restore` だけを外す: 同じ変更を捨てる別の書き方で、作業が止まる。
2. `git clean` と `git stash drop`・`git stash clear` も外す: 利用者のファイル(前提5)と、同時に動くほかのセッションの変更(前提4)を消しうる。`git clean` の代わりは `trash` があり、stash は残しても作業が進むので、止めても作業は止まらない。
3. `git restore --staged` のように、ファイルの中身を変えない形だけを外す: 変更を捨てるときに、今と同じく止まる。

## 理由

1. ADR 0214-1 の目的では、作業の途中の一時的な変更は、利用者に確かめずに捨ててよい。
2. 利用者しか知らない事情: 聞かれて止まると、夜の間に作業を任せられない。
3. 1つのファイルに利用者の書きかけが混ざっていても、フックは見分けられない。見分けるのは、ADR 0214-1 の目的を読んだ Claude に任せる。
