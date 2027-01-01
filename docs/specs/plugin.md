# plugin

## 振る舞い

- リポジトリの直下の `.claude-plugin/marketplace.json` は、名前 `agent-config` のマーケットプレイスで、プラグイン `agent-config` だけを持ち、そのソースは、このリポジトリのブランチ `plugin` の根。(ADR 0190-1・0190-6)
- `claude/.claude-plugin/plugin.json` は、名前 `agent-config` のプラグインの定義。`version` を書かず、インストールの版は、ソースのコミットで決まる。(ADR 0190-1)
- プラグインは、`claude/skills/` の skill と、`claude/output-styles/` の output style と、`claude/hooks/hooks.json` が登録するフックと mod を持つ。`hooks` のフックのコマンドは、`${CLAUDE_PLUGIN_ROOT}/hooks/<ファイル>` を Python で動かし、`modules` の mod は、`claude/hooks/` にある TypeScript のファイルを指す。(ADR 0190-1・0207-3)
- `claude/` の根に CLAUDE.md を置かない。全体の CLAUDE.md は `claude/rules/CLAUDE.md` に置き、フック `load_global_rules.py` が読ませる。(ADR 0190-2)
- output style `agent-config` は、プラグインが有効な間、利用者の `outputStyle` の設定によらず使われる。(ADR 0190-5)
- skill とフックが読ませる文の中の、プラグインのファイルのパスは、`${CLAUDE_PLUGIN_ROOT}/<プラグインの根からのパス>` で書く。(ADR 0190-1)
- 最新の版: 圧縮の直後に渡す規則を読むプラグインの根は、`${CLAUDE_CONFIG_DIR:-~/.claude}/plugins/installed_plugins.json` の `plugins` の全部の項目のうち、`installPath` が、動いているフックのプラグインの根と同じ親フォルダにあり、そのフォルダが今もあるものの中で、`lastUpdated` が最も新しいもの。ファイルが無いか読めない・形が違う・当てはまる項目が無いときは、動いているフックのプラグインの根。(ADR 0216-3)
