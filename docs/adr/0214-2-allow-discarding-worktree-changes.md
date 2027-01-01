# 0214-2 作業ツリーの変更を捨てる git の操作は、フックで聞かず、止めない

状態: 採用
日付: 2027-01-01
対象: block_irreversible_operations.py
置き換える: 0190-4 の、`git restore` を聞く所と、`git reset --hard`・`git checkout --` を止める所
決定者: 利用者

## 前提

1. Claude は、ふだんの作業を、タスクごとの worktree(クラウドなら、クラウドの作業ブランチ)でする。元のフォルダで動くのは、チームを管理する会話と、チケットだけのリポジトリの作業。
2. コミットしたものは、worktree の中のファイルを消しても `.git` に残る。`git reset --hard` で外れたコミットも、`git gc` が消すまで reflog から戻せる(https://git-scm.com/docs/git-gc)。
3. `.git` は、同じリポジトリの全部の worktree で共用する。`git stash` の中身もその1つ(https://git-scm.com/docs/git-worktree)。
4. `git clean` は、git に入れていないファイルを消し、`-x` か `-X` を付けると、`.gitignore` に当たる設定ファイルなども消す(https://git-scm.com/docs/git-clean)。元のフォルダには、利用者のそういうファイルがある。
5. PowerShell の `git checkout --`・`git stash drop`・`git stash clear` と、どちらのシェルの `--` の無い `git checkout <パス>` も、前から止めていない。

## 決めたこと

`git restore`・`git reset --hard`・`git checkout -- <パス>` を、フックと利用者の PC の `settings.json` の規則から外し、`git clean` と、Bash の `git stash drop`・`git stash clear` を止める今の規則は残す。

## 捨てた案

1. `git restore` だけを通す: 同じ変更を捨てる別の書き方で、作業が止まる。
2. `git clean` を、作業用の worktree の中だけ通す: 元のフォルダで走るものと見分けるコードが要る。`trash` で代われるので、止めても作業は止まらない。
3. `git clean` を、どこでも通す: 元のフォルダの、利用者のファイルを消しうる(前提4)。
4. `git restore`・`git reset --hard`・`git checkout -- <パス>` も、元のフォルダでは止める: 利用者の依頼は `git restore` を通すことで、この3つは、git に入れていないファイルを消さない。
5. `rm -r` も、worktree の中なら通す: 消す先が中か外かを、コマンドの文字から確かに見分けられない。`trash` で代われるので、止めても作業は止まらない。
6. Claude がフックと設定の規則の行を消す: Claude 自身を止める安全フックと許可の規則を緩めることは、Claude Code の組み込みの規則が、利用者に頼まれても Claude にさせない。利用者が自分で消す。

## 理由

1. 利用者しか知らない事情: 作業ブランチの中は、最悪、壊れてもよい。過剰に止められると、夜の間に作業を任せられない。
2. ADR 0214-1 の目的が守るのは成果物と利用者のファイルで、worktree の中にあるのは作業の途中のもの。成果物は、コミットで残る(前提2)。
3. 元のフォルダの3つの操作(捨てた案4)で、利用者の書きかけを捨てないことは、ADR 0214-1 の目的を読んだ Claude に任せる。
