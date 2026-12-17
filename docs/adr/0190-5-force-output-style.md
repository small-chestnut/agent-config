# 0190-5 output style `agent-config` は、プラグインを有効にしたら、設定で選ばなくても使われる

状態: 採用
日付: 2026-12-17
対象: 全体
決定者: Claude
置き換える: 0135-1 の、ユーザーの設定で選ぶ所

## 前提

1. output style の frontmatter の `force-for-plugin: true` は、プラグインが有効な間、その output style を、利用者の `outputStyle` の設定より先に使わせる(https://code.claude.com/docs/en/output-styles.md)。
2. ADR 0138-1 は、ほかのリポジトリに output style を写し、別の output style が選ばれていれば何も変えずに止まると決めていた(写すのをやめるのは ADR 0190-7)。

## 決めたこと

output style `agent-config` の frontmatter に `force-for-plugin: true` を書き、`user-settings.json` の `outputStyle` を消す。

## 捨てた案

1. 利用者が設定で選ぶ: 要件 R2 の受け入れ条件 R2-1(プラグインのインストールだけ)に反する。

## 理由

1. 要件 R2-1。
2. 別の output style を使いたいリポジトリは、プラグインを有効にしないことで選べる(どのリポジトリで有効にするかは、タスク 0192 で決める)。
