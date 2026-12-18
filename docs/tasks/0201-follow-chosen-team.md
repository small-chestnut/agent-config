# 0201-follow-chosen-team 追うチームを選んで、そのチームの書き換えを追う

ステータス: 設計レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: 複数のチームが同時に書き換えるとき、どのチームの書き換えをエディタに出すかを選べるようにするこのタスクを、進めるか取りやめるかの答え(利用者は、この要件を聞いていないと言った) [0201-follow-chosen-team SE](#local_2e1941d6-0194-4133-8d8c-4a78d98df28d)
- [x] 1. やり方を決める(完了条件: 設計の節と ADR 0201-1 がコミットされている)
- [ ] 2. チームの一覧の行から、追うチームを選べるようにする(依存: 1)(完了条件: 手順1・2が済み、small のテストと lint が通る)
- [ ] 3. VS Code で、選んだチームの書き換えだけにエディタが飛ぶのを確かめる(依存: 2)(完了条件: 手順3の結果が「実装」の節にある)

## ゴール

複数のチームが同時に動くとき、利用者が選んだチームの書き換えだけを、エディタで追えるようにする。

範囲外: 役割(PG だけなど)を選んで追うこと(ADR 0201-1)。

## 要件

0197-vscode-task-team から分けたタスク。要件の番号は 0197 のもの。`0197-vscode-task-team/` の SVG は、`git show 82f1f1b:docs/tasks/0197-vscode-task-team/<ファイル名>` で読める。

### R14 追うチームを選んで、そのチームの書き換えを追う

- 要件: 複数のチームが同時に動くとき、利用者は、追うチーム(と役割)を選んで、そのチームの書き換えだけをエディタで追える。
- 決定者: 利用者
- なぜ: R5 の形で、追う相手を替えられることを決めており、R13 で複数のチームが同時に動くから。
- 受け入れ条件 R14-1: 2つのチームが同時に書き換えているとき、選んだチームの書き換えだけに、エディタが飛ぶ。
- 今分かっていること: File Change Follower 0.3.2 には、追うファイルを絞る設定 `fileChangeFollower.includePatterns`・`excludePatterns`・`respectGitignore` がある。

### 分けたタスク

### 決まっていない問い

## 設計

### 調べたこと

File Change Follower 0.3.2 の配布物(`~/.vscode/extensions/damianedwards.file-change-follower-0.3.2/out/`)を、この PC で 2026-12-18 に読んだ。

1. 追うかは、`vscode.workspace.asRelativePath(<ファイル>, false)` の相対パスを、`excludePatterns`(合えば追わない)・ルートの `.gitignore`(`respectGitignore` が true のとき)・`includePatterns`(どれかに合えば追う)の順に minimatch(`dot: true`)で照らして決める(`changeFollower.js` の `shouldFollowFile`)。書き換えたセッションは見ない。
2. 設定 `fileChangeFollower` が変わると、すぐ読み直す(`extension.js` の `onDidChangeConfiguration`)。
3. 追うのを始めるコマンドは `fileChangeFollower.enable`。

### ADR

- 0201-1 追うチームは、チームの worktree のパスを File Change Follower の追うファイルの絞り込みに入れて選ぶ(提案)。

### 置くファイルと名前・データ

R5-1: 作って足すのは、0200 で作ったチームの一覧の拡張機能への、追うチームを選ぶボタンだけ。File Change Follower に、一覧の行から追うフォルダを選ぶ手段が無いため。

- `claude/vscode-team-list/team_list.py`(PG): ノードに `follow` を足す(R14・ADR 0201-1)。
  - チームのノード(SE の行と、SE の無いタスクの見出し)は、チームのフォルダ(SE の行があれば SE の `cwd`、無ければ最初の PG・QA の `cwd`)。ただし、そのフォルダの要素の並びに、続いた `.claude`・`worktrees` が無ければ(リポジトリのフォルダそのもので、ほかのチームの書き換えと分けられない)、null。
  - ほかのノードは null。
- `claude/vscode-team-list/extension.js`・`package.json`(PG)(R14-1・ADR 0201-1):
  - `follow` のあるノードの `TreeItem.contextValue` を `team` にし、その行の右に目のボタン(`$(eye)`、`view/item/context` の `inline`)「このチームの書き換えを追う」(`agentConfigTeamList.follow`)を出す。
  - 押すと、`vscode.workspace.asRelativePath(vscode.Uri.file(follow), false)` の `\` を `/` にした `<相対パス>` で、ワークスペースの設定(`ConfigurationTarget.Workspace`)の `fileChangeFollower.includePatterns` を `["<相対パス>/**"]` にし、`fileChangeFollower.enable` を実行して、一覧を読み直す。
  - `<相対パス>` が絶対パスのまま(VS Code で開いたフォルダの外)なら、設定を変えずに「開いたフォルダの外のチームは追えません。そのリポジトリを VS Code で開いてください」を出す。`fileChangeFollower.enable` が無ければ、「File Change Follower が入っていません」を出す。
  - 一覧の見出しに、ボタン(`$(eye-closed)`)「すべての書き換えを追う」(`agentConfigTeamList.followAll`)を出す。押すと、ワークスペースの設定の `fileChangeFollower.includePatterns` を消し(`undefined`)、一覧を読み直す。
  - 描くとき、ワークスペースの設定の `fileChangeFollower.includePatterns` が、そのノードの `["<相対パス>/**"]` と同じなら、説明の末尾に「 · 追っている」を足す(どのチームを追っているかが分かるため)。
  - 両方のコマンドは、コマンドパレットに出さない(`when: false`)。
- `docs/specs/team_list.py.md`(SE): 上の振る舞いを足す。
- `claude/skills/task-team-lead/vscode.md` 5行目(SE): 利用者に伝える1行に、「SE の行の目のボタンで、そのチームの書き換えだけを追える」を足し、行の末尾に ADR 0201-1 を足す(R14)。
- `README.md` 63行目(SE): 「…チームの一覧を出し、追うチームを選ぶ」にする。

### 手順

1. SE が、ADR 0201-1・仕様・vscode.md・README を書いてコミットする(R14)。
2. PG が、`team_list.py`・`extension.js`・`package.json`・テストを直し、small のテストと lint を通す(R14-1)。
3. 利用者と、VS Code で次を確かめる(R14-1)。結果は「実装」の節に書く。
   - `install_team_list.py` で入れ直し、ウィンドウを読み直すと、SE の行に目のボタンが出る。
   - 2つのタスクの worktree で、ファイルを交互に書き換える(PL か SE が `.claude/worktrees/<名前>/` の下の試しのファイルを書き換えてよい)。片方の SE の目のボタンを押すと、その SE の行に「追っている」が出て、そのチームの書き換えだけにエディタが飛ぶ。もう片方に替えると、飛ぶ先も替わる。
   - 見出しの「すべての書き換えを追う」を押すと、両方の書き換えに飛ぶ。
   - 試しのファイルを消し、`.vscode/settings.json` を元に戻す。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| `tests/test_team_list.py`: SE の行の `follow` は SE の `cwd`、SE の無いタスクの見出しは最初の PG・QA の `cwd`、ほかのノードは null | small | R14-1 |
| `tests/test_team_list.py`: チームのフォルダが worktree でない(リポジトリのフォルダそのもの)なら `follow` は null(`\` 区切りと `/` 区切りの両方) | small | R14-1 |

### サブタスクの前提

## 実装

## レビュー

- [ ] 要件 R14 は「追うチーム(と役割)を選んで」で決定者は利用者だが、設計は役割で選ぶことをゴールの範囲外にし、ADR 0201-1 の決定者を Claude にしている。役割を外すことを利用者が決めたかがチケットに無い。利用者に役割を外してよいかを聞き、要件 R14 の文と ADR 0201-1 の決定者を、その答えに合わせる。
- [ ] Nit: ボタンが、VS Code で開いたフォルダ(利用者のリポジトリ)に `.vscode/settings.json` を作る・書き換えることが、設計と ADR 0201-1 に無い。そのファイルを git で管理しているリポジトリでは、本体の作業コピーにコミットしていない変更が残る。
