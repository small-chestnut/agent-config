# 0190-1 誰にでも寄与するファイルだけを `claude/` に置き、それを元にしたプラグイン `agent-config` を、このリポジトリから配る

状態: 採用
日付: 2026-12-17
対象: 全体
決定者: Claude

## 前提

1. プラグインは、`.claude-plugin/plugin.json` のあるフォルダを根に、`skills/`・`hooks/`・`output-styles/` を持つ。根の外のファイルは、インストールの先に写されない(https://code.claude.com/docs/en/plugins/manifest-reference.md・https://code.claude.com/docs/en/plugins/loading.md)。
2. タスク 0190 の要件 R6 は、配るための別のリポジトリを作らないと決めた。
3. ADR 0189-1 で、利用者にだけ寄与するファイルは、`owner-only.md`・Notion の skill 2つ・`team-kanban`・`user-settings.json` に分かれた。

## 決めたこと

`claude/` を、誰にでも寄与するファイルだけを持つプラグインの元にし、利用者にだけ寄与するファイルは `owner/` に移し、マーケットプレイスの定義は、このリポジトリの直下の `.claude-plugin/marketplace.json` に置く。

## 捨てた案

1. 赤のファイルを `claude/` に残し、`plugin.json` で配る skill を1つずつ並べる: どれを配るかが、ファイルの置き場で分からない。
2. 配るための別のリポジトリを作る: 要件 R6 に反する。

## 理由

1. 配るものと配らないものがフォルダで決まり、配る仕組みがファイルの中身を知らずに済む(ADR 0189-1 の理由2と同じ向き)。
2. タスク 0191 で、`owner/` をそのまま利用者の非公開のリポジトリに移せる。
