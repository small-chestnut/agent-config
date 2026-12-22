# 0209-team-list-speed VS Code の「チーム」の一覧が、更新に 10 秒以上かかる

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. 「チーム」の一覧が数秒で更新される(完了条件: R1-1 と R1-2 を、この PC で測って満たす)

## ゴール

VS Code の「チーム」の一覧が、会話が増えても打ち切られずに、数秒で更新される。

範囲外: 一覧に出す会話・並び・印。

## 要件

### R1 会話ごとに全部のフォルダを探し直さない

- 要件: 会話の記録のファイルを、会話1件ごとに `~/.claude/projects` の下の全部のフォルダから探すのをやめ、フォルダを1回だけ調べて、会話の id からファイルを引く。
- 決定者: Claude
- なぜ: `team_list.py` の全体に 10〜18 秒かかり、`extension.js` は 20 秒で打ち切るので、超えると一覧が出ない。2026-12-22 に測ると、`team_list.py` の `read_updated` が、66 件の会話で 11.5 秒かかっていた(`projects` の下は 5,919 フォルダ)。ほかは、`claude agents --json` が 0.5 秒、プロセスの一覧が 0.8 秒、保存ファイルが 0.2 秒。`account.py` の `read_owner` も同じ探し方をする。
- 受け入れ条件 R1-1: この PC で、`read_updated` を全部の会話にかける時間が、合わせて 2 秒以内。
- 受け入れ条件 R1-2: `team_list.py` の出力が、直す前と同じ。

## 設計

### ADR

新しく書かない。一覧に出すものと並びは変えず、ADR 0201-5(機能と使い勝手を落とさない)に沿う。

### 置くファイルと名前・データ

- `claude/vscode-team-list/transcripts.py`(R1): `find_transcripts(projects: Path) -> dict[str, list[str]]`。`<projects>/*/*.jsonl` を1回だけ調べ、会話の id(拡張子を除いたファイル名)から、記録のパスの一覧を引く辞書を返す。フォルダが無ければ空。`projects_dir` も `team_list.py` からここへ移す。
- `install_team_list.py` の `SOURCES` と、その仕様に、`transcripts.py` を足す(R1)。拡張機能に入れるファイルを、名前で並べているため。
- `team_list.py` の `read_updated` と `account.py` の `read_owner`(R1): 会話の id とフォルダの代わりに、記録のパスの一覧を受け取る。id をパスに組み込まなくなるので、id の記号の検査(`SESSION_ID`)は消す。

### 手順

1. `team_list.py` の `main` で、`claude agents --json` を読んだ後に辞書を1回作り(`main` の引数 `transcripts` で差し替えられる)、`read_updated` と `read_owner` に渡す。(R1)
2. この PC で、全部の会話の `read_updated` と辞書を作る時間を測る。(R1-1)
3. 同じ入力(会話の行・保存ファイル・アカウント)を、直す前と直した後のコードに渡し、出力を比べる。(R1-2)

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| フォルダの下の記録を、会話の id から引く(同じ id の記録がいくつかあれば全部・`.jsonl` でないファイルと、もう1つ下のフォルダの記録は入れない) | medium | R1-2 |
| フォルダが無ければ空 | medium | R1-2 |
| 今ある `read_updated`・`read_owner`・`CLAUDE_CONFIG_DIR` のテストを、新しい引数に合わせる | medium | R1-2 |
| 消す: sessionIdに区切りや記号があれば探さずnull | - | - |
| 消す: 記号を含むsessionIdは読まない | - | - |

## 実装

- R1-1: 66 件の会話で、辞書を作る時間も入れて 0.42 秒。`team_list.py` の全体は 3.3 秒。
- R1-2: 同じ入力を直す前と直した後のコードに渡し、出力が同じ。

## レビュー

- code-review(low): 指摘なし。
