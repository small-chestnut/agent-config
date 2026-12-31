# block_irreversible_operations.py

## 振る舞い

- ツールを使う前(PreToolUse)に、ツールの入力が、止める規則に当たれば、`permissionDecision` を `deny` にして、理由「取り返しのつかない操作なので止めた(当たった規則: `<規則>`)。消すなら `trash` を使う。それでも要る操作なら、利用者に、自分で実行してもらう。」を返す。(ADR 0190-4)
- 聞く規則は、Claude Code の設定ファイルを書く規則(`Edit(~/.claude/settings.json)`・`Edit(**/.claude/settings.json)`・`Edit(**/.claude/settings.local.json)`)で、当たれば、`permissionDecision` を `ask` にして、理由「Claude Code の設定(許可の規則・フックなど)を変える操作なので、利用者に確かめる(当たった規則: `<規則>`)。」を返す。(ADR 0190-4・0195-1)
- 1つの入力が、止めるものと聞くものの両方に当たれば、止める。(ADR 0190-4)
- 作業ツリーの変更を捨てる `git restore`・`git reset --hard`・`git checkout -- <パス>` は、止めず、聞かない。`git clean` は Bash でも PowerShell でも止め、`git stash drop`・`git stash clear` は Bash でだけ止める。(ADR 0214-2)
- 止める規則と聞く規則は、Claude Code の permissions と同じ形(`Bash(rm -r*)` のような、ツール名と、`*` が任意の文字列に当たる型)で、フックの中に並べる(止める規則 21個・聞く規則 3個)。(ADR 0190-4・0195-1・0211-1・0214-2)
- `git push` は、型でなく、`git_command_args.py` の `git_args` で読んだ引数で見る。`-C <フォルダ>` などの大域オプションや、リダイレクトが付いていても、同じに見る。(ADR 0211-1)
  - `--force`・`--mirror`・`--prune`、f を含む短いフラグ(`-f`・`-fu` など)、`+` で始まる refspec(`+main` など)のどれかがあれば止め、理由は「リモートの履歴を消す push なので止めた(当たった引数: `<引数>`)。履歴の書き換えを頼まれたら `--force-with-lease` を使う。」にする。
  - `--force-with-lease`(`=` の後に値を付けたものも)があれば、どの位置でも聞き、理由は「リモートの履歴を書き換える push なので、利用者に確かめる(当たった引数: `<引数>`)。」にする。
  - リモートのブランチを消す push(`--delete`・`-d`・`:<ブランチ>`)は、マージしたかに関わらず、止めず、聞かない。
- Bash と PowerShell のツールでは、コマンドを、`git_command_args.py` の `split_commands` で1つ1つのコマンドに分け、前後の空白を除いたそれぞれに型を当てる。
- `Edit(<パス>)` の型は、Edit・Write・MultiEdit・NotebookEdit のツールの対象のファイルのパスに当てる。`~` はホームのフォルダ、`**/` は0個以上のフォルダに当たる。パスの区切りは `/` と `\` を同じに扱う。
- どの規則にも当たらなければ、何も出さずに exit 0 で終わる。入力が JSON として読めなければ、何もしない。
