# load_global_rules.py

## 振る舞い

- セッションの始め(SessionStart で、`source` が `startup`・`clear`・`compact` のどれか)に、プラグインの `rules/CLAUDE.md` の中身を、SessionStart の追加の文脈(`hookSpecificOutput` の `additionalContext`)で Claude に渡す。(ADR 0190-2)
- `source` が `compact` のときは、インストールされている最新の版(`plugin.md` の「最新の版」の行)の `rules/` を読む。(ADR 0216-3)
- Windows で動いているときだけ、`rules/windows.md` の中身を、`rules/CLAUDE.md` の中身の後に、空行を1つ挟んで続ける。(ADR 0190-2)
- `source` が `resume`・`fork` のときと、`rules/CLAUDE.md` が無いときは、何も出さない。
- どの場合も exit 0 で終わる。
