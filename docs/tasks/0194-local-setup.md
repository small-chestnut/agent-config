# 0194-local-setup 自分の PC の git に agent-config と reo-config の規則を効かせる

ステータス: ヒアリング中
PC: Reo-Desktop

## 進捗

- 利用者待ち: LogiFee で agent-config を効かせたいのが利用者だけか、ほかの LogiFee の開発者もかの答え [0194-local-setup SE](#local_56a93655-3bee-4178-bc83-40778ef4d80a)
- [/] 1. やり方を決める(完了条件: 利用者が、LogiFee に agent-config を効かせるやり方と、どのリポジトリを変えるかに合意する)

## ゴール

利用者が、LogiFee で作業するとき、agent-config の規則が今の版で1つだけ効くようにするやり方が分かる。

範囲外: 未定

## 要件

### 分けたタスク

### 決まっていない問い

- LogiFee で agent-config を効かせたいのは、利用者だけか、ほかの LogiFee の開発者もか。
- 分かった事実: この PC には agent-config のプラグインがユーザーの範囲で入っていて、LogiFee でも効く。LogiFee には、廃止した `copy_into_repo.py` で写した前の版の写し(`.claude/agent-config/manifest.json` に並ぶ 17 ファイル)が残り、プラグインと両方が効く。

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
