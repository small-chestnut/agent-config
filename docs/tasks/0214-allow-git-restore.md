# 0214-allow-git-restore git restore を、利用者に確かめずに通す

ステータス: ヒアリング中
PC: Reo-Desktop

## 進捗

- 利用者待ち: `git restore` をどこまで聞かずに通すかの答え [0214-allow-git-restore SE](#local_2ee82d02-e61d-4eeb-bc5d-7c1cd066fc35)
- [/] 1. やり方を決める(完了条件: 通す範囲と「なぜ」を利用者が決め、設計に進むと言う)

## ゴール

Claude が `git restore` を走らせるとき、利用者に許可を聞いて止まらない。

## 要件

### 決まっていない問い

- コミットしていない変更を捨てる形の `git restore` も、聞かずに通すか。通すなら、捨てる直前の内容を残すか。安全の原則の目的「消したもの・書き換えたものは、いつでも元に戻せる」に関わる。
- なぜ通したいか。
- この PC の `~/.claude/settings.json` にも同じ聞く規則があり、別のリポジトリ reo-config の `owner/user-settings.json` から、Claude Code の起動のたびに書き直される。そちらの規則も消すか。

## 設計

## 実装

## レビュー
