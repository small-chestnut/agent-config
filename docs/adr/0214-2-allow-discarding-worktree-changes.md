# 0214-2 フックが止める操作を、作業用の worktree の外に及ぶものに絞る

状態: 提案
日付: 2027-01-01
対象: block_irreversible_operations.py
置き換える: 0190-4 の、`git restore` を聞く所と、`git reset --hard`・`git checkout --`・`git clean` を止める所
決定者: 利用者

## 前提

1. Claude は、ふだんの作業を、タスクごとの worktree(クラウドなら、クラウドの作業ブランチ)でする。元のフォルダで動くのは、チームを管理する会話と、チケットだけのリポジトリの作業。
2. コミットしたものは、worktree の中のファイルを消しても `.git` に残る。`git reset --hard` で外れたコミットも、`git gc` が消すまで reflog から戻せる(https://git-scm.com/docs/git-gc)。
3. `.git` は、同じリポジトリの全部の worktree で共用する。`git stash` の中身もその1つ(https://git-scm.com/docs/git-worktree)。
4. `git clean` は、git に入れていないファイルを消し、`-x` か `-X` を付けると、`.gitignore` に当たる設定ファイルなども消す(https://git-scm.com/docs/git-clean)。元のフォルダには、利用者のそういうファイルがある。
5. PowerShell の `git checkout --`・`git stash drop`・`git stash clear` と、どちらのシェルの `--` の無い `git checkout <パス>` も、前から止めていない。

## 決めたこと

フックと利用者の PC の `settings.json` は、作業用の worktree の外に及ぶ操作だけを止め、中で済む `git restore`・`git reset --hard`・`git checkout -- <パス>` と、worktree の中で単独で走らせる `git clean` を通す(詳しい文は仕様 `docs/specs/block_irreversible_operations.py.md`)。

## 捨てた案

1. `git restore` だけを通す: 同じ変更を捨てる別の書き方で、作業が止まる。
2. `git clean` を、worktree の中でも止める: 中のものは作業の途中のもので、守る理由が無い。
3. `git clean` を、どこでも通す: 元のフォルダの、利用者のファイルを消しうる(前提4)。
4. `git restore`・`git reset --hard`・`git checkout -- <パス>` も、元のフォルダでは止める: 利用者の依頼は `git restore` を通すことで、この3つは、git に入れていないファイルを消さない。
5. `rm -r` も、worktree の中なら通す: 消す先が中か外かを、コマンドの文字から確かに見分けられない。`trash` で代われるので、止めても作業は止まらない。
6. `git clean` の前の `cd` や `-C` の行き先をたどり、走るフォルダが worktree の中なら通す: `cd "$MAIN"`・`cd ~/…`・`(cd … && git clean)` のように、コマンドの文字から行き先を読めない書き方があり、元のフォルダの `git clean` が通る(2027-01-01 の設計レビューで、試作して確かめた)。

## 理由

1. 利用者しか知らない事情: 作業ブランチの中は、最悪、壊れてもよい。過剰に止められると、夜の間に作業を任せられない。
2. ADR 0214-1 の目的が守るのは成果物と利用者のファイルで、worktree の中にあるのは作業の途中のもの。成果物は、コミットで残る(前提2)。
3. 元のフォルダの3つの操作(捨てた案4)で、利用者の書きかけを捨てないことは、ADR 0214-1 の目的を読んだ Claude に任せる。
