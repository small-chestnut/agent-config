# 0207-role-model-effort 役割ごとのモデルと effort を見直す

ステータス: ヒアリング中
PC: Reo-Desktop

## 進捗

- 利用者待ち: PG を Opus の low、PL・SE・QA を Opus の high に固定してよいかの答え [0207-role-model-effort SE](#local_2a3ea6a1-bd72-4b6c-b3f7-250b3c2249ae)
- [/] 1. やり方を決める(完了条件: 役割ごとのモデルと effort を利用者が決め、設計に進めると言う)

## ゴール

task-team の役割ごとのモデルと effort を、Opus の high と Sonnet の high の分け方から、Opus の high と Opus の low の分け方に替え、役割で固定する。

範囲外: Fable を役割に割り当てること(利用者は、今のところ選択肢にならなそうと見ている)。

## 要件

### R1 Sonnet の high を使わず、Opus の high と Opus の low で分ける

- 要件: 役割ごとのモデルと effort を、Opus の high と Opus の low の2つで分け、役割で固定する。
- 決定者: 利用者
- なぜ: Opus 5.6 は low でも総合スコアが 59 というデータがあり、数字を単純に信用はしないが、版が上がって Sonnet も Opus もモデルが改善されたことは明らかだから。

### 決まっていない問い

- QA を、いつも Opus の high に固定するか、今の Sonnet の high に替える場面(設計レビューをしないタスク)で Opus の low に替えるか。

## 設計

### ADR

### 置くファイルと名前・データ

- 根拠の数字(2026-12-22 に読んだ):
  - Artificial Analysis の Intelligence Index v5.1(総合スコア・1タスクの平均の費用・時間): Sonnet 5.6 の high は 54・$1.42・5.9分、Opus 5.6 の low は 59・$1.44・4.2分、medium は 59・$1.62・4.6分、high は 61・$2.20・5.7分。同じページの Terminal-Bench 4.1 は、Sonnet の high 57.1%、Opus の low 64.6%、medium 66.2%、high 67.7%(https://artificialanalysis.ai/models/comparisons/claude-opus-5-6-vs-claude-sonnet-5-6)。
  - 公式の effort の手引きは、Opus 5.6 は medium から始め、品質が保てる所で low を使うよう勧める(https://platform.claude.com/docs/en/build-with-claude/effort)。
  - Claude Code の手引きは、チームの仲間に Sonnet を勧める(https://code.claude.com/docs/en/costs)。

### 手順

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|

### サブタスクの前提

## 実装

## レビュー
