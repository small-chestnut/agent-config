# install_team_list.py

## 振る舞い

- `python install_team_list.py` で、チームの一覧の拡張機能(`agent-config.team-list`)を、VS Code に入れる。引数があるときは、使い方を標準エラーに出し、終了コード 2 で終わる。(ADR 0200-1)
- 拡張機能のファイルは、同じフォルダの `package.json`・`extension.js`・`team_list.py`・`changed_files.py`・`emit_json.py`・`desktop_sessions.py`・`account.py`・`release_desktop_process.py`・`resources/` の下の全部。
- 版は `1.0.<n>`。`<n>` は、ファイルのパスと中身の SHA-256 の先頭8桁を16進数として読んだ整数。中身が変われば版が変わる。
- `code --list-extensions --show-versions` に `agent-config.team-list@<版>` が(大文字と小文字を区別せずに)あれば、何も入れず、「チームの一覧の拡張機能は入っています」を標準出力に出して、終了コード 0 で終わる。
- 無ければ、`.vsix`(zip)を一時フォルダに作り、`code --install-extension <.vsix> --force` で入れ、「チームの一覧の拡張機能を入れました」を標準出力に出して、終了コード 0 で終わる。
  - `.vsix` には、`extension.vsixmanifest`・`[Content_Types].xml`・`extension/` の下にファイルを入れる。`extension/package.json` の `version` は、決めた版に書き換える。
- `code` が無ければ、その旨を1行、標準エラーに出し、終了コード 1 で終わる。`code` が失敗したら、その出力を標準エラーに出し、終了コード 1 で終わる。
