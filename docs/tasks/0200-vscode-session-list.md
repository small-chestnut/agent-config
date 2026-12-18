# 0200-vscode-session-list 左のセッションの一覧に、話す相手だけを並べる

ステータス: 設計中
PC: Reo-Desktop

## 進捗

- 利用者待ち: VS Code の Sessions の一覧に、試しのセッションがどう出るかを見てもらう [0200-vscode-session-list SE](#local_2e1941d6-0194-4133-8d8c-4a78d98df28d)
- [/] 1. VS Code の Sessions の一覧に、worktree のセッションとアーカイブの印を付けたセッションがどう出るかを試す(完了条件: 試した結果が設計の節にある)
- [ ] 2. 一覧の出し方を決め、PL の VS Code の手順に書く(依存: 1)(完了条件: 規則の文がコミットされている)
- [ ] 3. 2つのチームを回して、一覧に PL と各 SE が出て、PG・QA が畳まれるのを確かめる(依存: 2)(完了条件: 利用者と確かめた結果が「実装」の節にある)

## ゴール

VS Code の左のセッションの一覧で、利用者が普段話す PL と SE だけが見え、PG・QA がずらずら並ばないようにする。

範囲外: デスクトップアプリの一覧(今の折りたたみとピン留めのまま)。追うチームを選ぶこと(0201-follow-chosen-team)。

## 要件

0197-vscode-task-team から分けたタスク。要件の番号は 0197 のもの。`0197-vscode-task-team/` の SVG は、`git show 82f1f1b:docs/tasks/0197-vscode-task-team/<ファイル名>` で読める。

### R10 左のセッションの一覧に、話す相手だけを並べる

- 要件: VS Code の左のセッションの一覧では、利用者が普段話す PL と SE(複数のチームなら 0197・0198・0199…の SE)だけが見え、PG・QA は普段は並ばない。今のデスクトップアプリの折りたたみとピン留め(`0197-vscode-task-team/r10-session-list.svg`)は、それをデスクトップアプリで一番よく表せた手段で、VS Code で同じ手段にする必要は無い。R5 の `vscode-env.svg` の左の一覧(役割を平らに並べたもの)は、これで置き換える。
- 決定者: 利用者
- なぜ: 利用者が普段話す相手は PL と SE だけなので、ほかがずらずら並んで認知負荷にならないように、PG・QA を隠したいから。
- 受け入れ条件 R10-1: 複数のチームが回っているとき、VS Code の左の一覧で、PL と各チームの SE が見つけやすく出て、PG・QA は利用者が見ようとするまで並ばない。

### 分けたタスク

### 決まっていない問い

- PL が会話の記録の隣に置いたアーカイブの印(`archived.json`)で、そのセッションが、Sessions の一覧の畳まれた「Archived」の区分に移るか(手順1で確かめる)。

## 設計

### 調べたこと

VS Code の拡張機能 Claude Code 2.1.352 と Claude Code 2.1.325 の CLI を、この PC で 2026-12-18 に読んだ(公式の資料に一覧の作りの記載が無いため、配布物の JavaScript を読んだ)。

1. Sessions の一覧は、VS Code で開いた1つ目のフォルダのパスから会話の記録のフォルダ(`~/.claude/projects/<パスの記号を - にした名前>`)を決め、worktree を含めない設定(`includeWorktrees: false`)で読む。
2. `claude --bg -w <名前>` のセッションの会話の記録は、本体のリポジトリでなく、worktree のパスの名前のフォルダ(`~/.claude/projects/C--Users-Reo-dev-projects-agent-config--claude-worktrees-<名前>`)に置かれる(この PC で `claude --bg -w probe-0200` を始めて確かめた)。
3. 一覧のグループと、一覧で押したアーカイブは、VS Code の中の記憶(`globalState`)にあり、外のプログラムから書けない。
4. 会話の記録 `<id>.jsonl` の隣の `<id>/archived.json`(`{"archived": true, "at": "<時刻>", "by": "cli"}`)は、CLI の `/resume` の一覧のアーカイブが書く印で、拡張機能の一覧もこれを読んでアーカイブ済みとする。アーカイブ済みは、既定で畳まれた「Archived」の区分に出る。
5. その印は、`at` より後に人が送った入力が会話の記録に入ると、CLI が外す。`SendMessage` で届いた連絡(`origin.kind` が `peer`)では外れない。

### 試した結果

1. VS Code で本体のリポジトリを開くと、Sessions の一覧(Local)に、worktree の中に始めた `probe-0200` も、worktree の名前の札付きで出る。調べたこと1の読みは外れで、SE・PG・QA は一覧に出る。デスクトップアプリのセッション(ほかのタスクの PG・QA も)も同じ一覧に出る。
2. `archived.json` を置いた `probe-0200 archived` は、置いた約2分後の一覧で、畳まれた「Archived sessions」でなく、ほかと同じ所に出た。ウィンドウを読み直した後も同じ。外から置いた印では、VS Code の一覧のアーカイブにならない。
3. 一覧から外れる「プログラムから動かすセッション」(会話の記録の `entrypoint` が `sdk-cli` など)にしようと、環境変数 `CLAUDE_CODE_ENTRYPOINT=sdk-cli` を付けて `claude --bg` で始めても、記録は `cli` のままだった。
4. よって 2.1.352 の拡張機能では、PL が外から PG・QA を一覧から隠す・畳む手段が無い。一覧で隠せるのは、利用者の手の操作(右クリックの Archive・Move to Group・検索・絞り込み)と、設定 `claudeCode.archiveInactiveSessions`(しばらく動かないセッションを自動でアーカイブする)だけ。

### ADR

### 置くファイルと名前・データ

### 手順

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|

### サブタスクの前提
