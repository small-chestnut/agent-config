# 0195-settings-deny Claude に .claude/settings.json を書き換えさせない規則の見直し

ステータス: ヒアリング中
PC: Reo-Desktop

## 進捗

- 利用者待ち: 規則をどうするか(残す・確かめてから書かせる・外す)の答え [0195-settings-deny SE](#local_3a4b44f0-8d44-4c25-b67a-aeba5391bfb7)
- [/] 1. やり方を決める(完了条件: 規則をどうするかを利用者が決め、要件に書いてある)

## ゴール

Claude に `.claude/settings.json` を書き換えさせない deny の規則を、利用者の手間と安全の釣り合う形にする。

範囲外: 未定

## 要件

### 分けたタスク

### 決まっていない問い

- Q1 プラグインのフック `block_irreversible_operations.py` の `Edit(**/.claude/settings.json)` などの規則を、止めたまま残すか、利用者に確かめてから書かせる(ask)か、外すか。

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
