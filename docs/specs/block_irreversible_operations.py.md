# block_irreversible_operations.py

## 振る舞い

- ツールを使う前(PreToolUse)に、ツールの入力が、止める規則に当たれば、`permissionDecision` を `deny` にして、理由「取り返しのつかない操作なので止めた(当たった規則: `<規則>`)。消すなら `trash` を使う。それでも要る操作なら、利用者に、自分で実行してもらう。」を返す。(ADR 0190-4)
- 聞く規則に当たれば、`permissionDecision` を `ask` にして、理由「元に戻せないことがある操作なので、利用者に確かめる(当たった規則: `<規則>`)。」を返す。止める規則と聞く規則の両方に当たれば、止める。(ADR 0190-4)
- 聞く規則のうち、Claude Code の設定ファイルを書く規則(`Edit(~/.claude/settings.json)`・`Edit(**/.claude/settings.json)`・`Edit(**/.claude/settings.local.json)`)に当たれば、理由は「Claude Code の設定(許可の規則・フックなど)を変える操作なので、利用者に確かめる(当たった規則: `<規則>`)。」にする。(ADR 0195-1)
- 止める規則と聞く規則は、Claude Code の permissions と同じ形(`Bash(rm -r*)` のような、ツール名と、`*` が任意の文字列に当たる型)で、フックの中に並べる。中身は、このフックを作る前の `claude/project-settings.json` の deny 44個と ask 4個から、設定ファイルを書く3個を聞く規則に移したもの(止める規則 41個・聞く規則 7個)。(ADR 0190-4・0195-1)
- Bash と PowerShell のツールでは、コマンドを、`git_command_args.py` の `split_commands`(`block_history_erasing_push.py` も使う区切り方)で1つ1つのコマンドに分け、前後の空白を除いたそれぞれに型を当てる。
- `Edit(<パス>)` の型は、Edit・Write・MultiEdit・NotebookEdit のツールの対象のファイルのパスに当てる。`~` はホームのフォルダ、`**/` は0個以上のフォルダに当たる。パスの区切りは `/` と `\` を同じに扱う。
- どの規則にも当たらなければ、何も出さずに exit 0 で終わる。入力が JSON として読めなければ、何もしない。
