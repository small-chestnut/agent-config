# load_admin_repo_rules.py

## 振る舞い

- セッションの始め(SessionStart で、起動・再開・`/clear`・圧縮のどれでも)に、標準入力の `cwd`(無ければ今のフォルダ)のリポジトリで利用者が管理者相当なら、`admin_repo_rules.md` の中身の `${CLAUDE_PLUGIN_ROOT}` をプラグインの根のパスに置き換えた文を、SessionStart の追加の文脈(`hookSpecificOutput` の `additionalContext`)で Claude に渡す。管理者相当でなければ、何も出さない。(ADR 0189-2)
- `source` が `compact` のときは、インストールされている最新の版(`plugin.md` の「最新の版」の行)の `hooks/admin_repo_rules.md` を読み、プラグインの根のパスも、その版のものにする。(ADR 0216-3)
- 管理者相当は、git のリポジトリで、リモートが1つも無いか、リモートの1つ1つが GitHub の URL(https・ssh・`git@github.com:持ち主/名前` の形)で、リモートの1つ1つについて `gh api repos/<持ち主>/<名前>` の `permissions.admin` が `true`。(ADR 0189-2)
- git のリポジトリでない・GitHub でないリモートがある・URL から持ち主と名前が取れない・`gh` が無いか失敗する・`gh` の答えが JSON のオブジェクトでないか `permissions.admin` が `true` でない・全体で10秒を超える、のどれかなら、管理者相当としない。(ADR 0189-2)
- 特定の利用者の名前を持たない。持ち主かどうかでなく、`gh` が返す利用者の権限で判定する。(ADR 0189-2)
- どの場合も exit 0 で終わる。
