# 0194-local-setup 自分の PC の git に agent-config と reo-config の規則を効かせる

ステータス: ヒアリング中
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [/] 1. やり方を決める(完了条件: 利用者が、LogiFee に agent-config を効かせるやり方と、どのリポジトリを変えるかに合意する)

## ゴール

LogiFee の開発者のだれが LogiFee で作業しても、agent-config の規則が今の版で1つだけ効く。

範囲外: agent-config と reo-config の変更(変える所は LogiFee だけ)。

## 要件

### R1 ほかの LogiFee の開発者にも効かせる

- 要件: agent-config は、利用者だけでなく、ほかの LogiFee の開発者の Claude Code でも、LogiFee で効く。
- 決定者: 利用者
- なぜ: 利用者は理由を言っていない。
- 受け入れ条件 R1-1: agent-config のプラグインが入っていない PC で LogiFee を開くと、Claude Code が、マーケットプレイス `agent-config`(GitHub の `small-chestnut/agent-config`)のプラグイン `agent-config` を入れるよう案内する。

### R2 前の版の写しを消す

- 要件: LogiFee から、`copy_into_repo.py` で写した agent-config の写しと、写しを前提にした規則・設定・スクリプトを消し、agent-config はプラグインからだけ効く。
- 決定者: Claude
- なぜ: この PC では、プラグイン(今の版)と LogiFee の写し(前の版。`.claude/agent-config/manifest.json` に並ぶ 17 ファイル)の両方が効いて、同じ規約と skill が2つずつ読まれ、版の違う所でどちらに従うか迷う。agent-config は写しの仕組みを廃止した(agent-config の ADR 0190-7)。
- 受け入れ条件 R2-1: LogiFee に、`.claude/agent-config/manifest.json` と、そこに並ぶファイルが無い。
- 受け入れ条件 R2-2: LogiFee の規則・設定・スクリプト・テストに、写しと `copy_into_repo.py` を前提にした所が無い。

### 分けたタスク

### 決まっていない問い

- この変更は LogiFee だけにかかり、agent-config に変える所は無い。LogiFee のタスクとして LogiFee のチームで進めるか(PL が決める)。

## 設計

### ADR

### 置くファイルと名前・データ

### 手順

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|

### サブタスクの前提

## 実装

## レビュー
