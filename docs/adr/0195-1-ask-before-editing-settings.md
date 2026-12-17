# 0195-1 Claude Code の設定ファイルの書き換えは、止めずに利用者に確かめる

状態: 提案
日付: 2026-12-17
対象: block_irreversible_operations.py
置き換える: 0190-4 の、`Edit(~/.claude/settings.json)`・`Edit(**/.claude/settings.json)`・`Edit(**/.claude/settings.local.json)` を止める規則に置く所
決定者: 利用者

## 前提

1. Claude Code の設定ファイルには、許可の規則(allow・deny・ask)・確認の出し方(`defaultMode`)・自動で走るコマンド(`hooks`)・プラグインとマーケットプレイスを書ける(https://code.claude.com/docs/en/settings)。
2. PreToolUse のフックの `permissionDecision` の `ask` は、ツールを使う前に利用者に確認の画面を出し、`permissionDecisionReason` は利用者に見せる(https://code.claude.com/docs/en/hooks)。
3. Claude Code は、フックが無くても、`.claude` フォルダの下への書き込みを守られた場所として扱い、default と acceptEdits では確認の画面を出し、auto では分類器が決め、bypassPermissions では通す(https://code.claude.com/docs/en/permission-modes の Protected paths)。
4. auto モードでは、フックが ask を返しても、守られた場所への書き込みは、確認の画面の前に分類器が止めることがある(https://code.claude.com/docs/en/hooks の PreToolUse `ask` decisions in auto mode)。
5. 止める規則のままでは、プラグインやマーケットプレイスを設定に書くだけの作業でも、利用者が中身を手で置き換えるしかない(LogiFee の作業で起きた)。

## 決めたこと

3つの設定ファイルの書き換えを、フックの止める規則から、利用者に確かめる規則に移す。

## 捨てた案

1. 止める規則のまま残し、Claude が新しい中身をファイルにして、利用者が置き換えのコマンドを1行実行する: 書くたびに利用者の手作業が残る。
2. 規則から外す: auto では分類器だけが決め、bypassPermissions では確認なしに通すので、許可の規則やフックが、利用者の知らないうちに書き換わりうる。

## 理由

1. 利用者しか知らない事情: 止めたままだと面倒だが、無条件に書き換えさせるのはよくないので、確認を挟む。auto モードでは確認の画面の前に止まることがある(前提4)と分かった上で、確認有りで進めると決めた。
2. 確認の画面で差分を見て許可するのは毎回利用者なので、全体の CLAUDE.md の「permissions・フック・サンドボックスを変える・緩める・迂回するのは、利用者に頼まれたときだけ」は、フックでも守られる。
3. `Edit(~/.claude/CLAUDE.md)` は設定ファイルでなく、利用者の話題の外なので、止める規則に残す。
