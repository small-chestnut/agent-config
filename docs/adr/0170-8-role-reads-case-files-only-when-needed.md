# 0170-8 一部のタスクでしか起きない場面の手順は、役割の skill のフォルダのファイルに分け、その場面になったときだけ読む

状態: 採用
日付: 2026-12-14
対象: 全体

## 前提

- skill の名前と説明は、どのリポジトリのどの会話でも毎回読まれ、本文は使うときだけ読まれる。skill のフォルダのほかのファイルは、本文が指したときだけ読まれる(https://code.claude.com/docs/en/best-practices・https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)。
- インストールは、skill のフォルダの直下のファイルをみな置く(ADR 0087-4)。
- skill `task-team-lead` の本文の多くは、ほかの PC から続ける・マージの後の CI が赤・分けたタスクを続ける、などの一部のタスクでしか起きない場面の手順だった。task-team の ADR・チケットの書き方の文書・モデルの決め方は、それぞれ別の skill で、名前と説明が毎回読まれていた。

## 決めたこと

一部のタスクでしか起きない場面の手順は、その場面を受け持つ役割の skill のフォルダのファイル(`task-team-lead/other-pc.md`・`task-team-lead/after-merge-ci.md`・`task-team-lead/continue-team.md`・`task-team/repo-ticket-format.md`・`task-team-lead/repo-ticket-format.md`・`task-team-se/adr.md`)に置き、本文から、どの場面で読むかと一緒に指す。skill `task-team-adr`・`task-team-repo-ticket-format`・`task-team-model-assignment` は消す。

## 捨てた案

1. 今のまま、全部を本文に置く: どのタスクでも、起きない場面の手順まで読む。
2. 場面ごとに skill を分ける: 名前と説明が、どのリポジトリのどの会話でも毎回読まれる。

## 理由

1. 公式の手引きの段階的な開示(progressive disclosure)のとおり、要る場面でだけ読ませる。
2. 利用者しか知らない事情: 「整理して、構造的に書けばいいじゃん！で、PL/SE/PG/QAが、必要な文章だけを読めばいいじゃんか！」(2026-12-14)。
