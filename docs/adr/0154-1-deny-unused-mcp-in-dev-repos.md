# 0154-1 開発のリポジトリの会話から、使わない MCP サーバーを、そのリポジトリの settings.local.json の deny で外す

状態: 採用
日付: 2026-12-12
対象: 全体

## 前提

- どのセッションも、最初の呼び出しで約10万トークンを読み、その約3割が、つながっている MCP サーバーの道具の名前(約470個)と使い方の説明だった(2026-12-12 の 0154 の QA の記録)。
- Claude のデスクトップアプリは、git が無視する `.claude/settings.local.json` を、新しい worktree に写す(ほかのリポジトリのタスクの worktree で、本体と同じ中身だった)。
- 道具の名前だけの deny(`mcp__<サーバー名>`)は、その道具を Claude のコンテキストから外す(https://code.claude.com/docs/en/permissions.md 。2026-12-12 に読んだ)。遅延の道具の一覧からも外れるかは、文書に無い。

## 決めたこと

ほかのリポジトリ1つと agent-config の本体の、2つの `.claude/settings.local.json` の `permissions.deny` に、開発で使わない MCP サーバーの名前を、利用者が書き足す(書く中身は 0154 のチケットの設計)。

## 捨てた案

1. コネクタをアカウントごと切る(`set_session_connector_enabled`): 切り替えはアカウント全体に効き、開発でない会話でも使えなくなる(道具の説明)。
2. `deniedMcpServers`・`disableClaudeAiConnectors` をリポジトリの設定に書く: デスクトップアプリの会話では、管理された設定からしか効かない。デスクトップの拡張機能(Blender など)には、リポジトリだけで外す手段が文書に無い(https://code.claude.com/docs/en/managed-mcp.md 。2026-12-12 に読んだ)。
3. リポジトリにコミットする `.claude/settings.json` に書く: そのリポジトリはほかの人も使うので、利用者だけのコネクタを、ほかの人の設定に入れることになる。
4. agent-config の `user-settings.json` に書く: PC のどの会話にも効き、開発でない会話で使えなくなる。
5. Claude が設定を書く: `Edit(**/.claude/settings.local.json)` は deny で止めていて、シェルで書けば迂回になる。

## 理由

1. `settings.local.json` は、そのリポジトリと、そこから作る worktree の会話にだけ効き、ほかのフォルダの会話と、ほかの人には効かない。
2. 名前だけの deny は、どこから来た MCP サーバー(claude.ai のコネクタ・デスクトップの拡張機能・利用者の設定)でも、道具の名前で効く。
3. 利用者しか知らない事情: 開発チームの会話では、Gmail・Google カレンダー・Blender・ComfyUI・音声読み上げ・Hugging Face を使わない。
