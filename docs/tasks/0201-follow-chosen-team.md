# 0201-follow-chosen-team 書き換えをエディタに表示するチームを選ぶ

ステータス: ヒアリング中
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 設計の節と ADR 0201-1 がコミットされている)
- [x] 2. チームの一覧の行から、エディタに表示するチームを選べるようにする(依存: 1)(完了条件: 手順1・2が済み、small のテストと lint が通る)
- [/] 3. VS Code で、選んだチームの書き換えだけにエディタが飛ぶのを確かめる(依存: 2)(完了条件: 手順3の結果が「実装」の節にある)

## ゴール

複数のチームが同時に動くとき、利用者が選んだチームの書き換えだけを、エディタに表示できるようにする。

範囲外: 役割(PG だけなど)を選んで表示すること(ADR 0201-1)。

## 要件

0197-vscode-task-team から分けたタスク。要件の番号は 0197 のもの。`0197-vscode-task-team/` の SVG は、`git show 82f1f1b:docs/tasks/0197-vscode-task-team/<ファイル名>` で読める。

### R14 エディタに表示するチームを選ぶ

- 要件: 複数のチームが同時に動くとき、利用者は、チームの一覧で、書き換えをエディタに表示するチームを選び、そのチームの書き換えだけをエディタで見られる。表示中のチームは、行の頭の目のマークで分かる。役割では選ばない(`0201-follow-chosen-team/team-list-eye.svg`)。
- 決定者: 利用者
- なぜ: R5 の形で、エディタに表示する相手を替えられることを決めており、R13 で複数のチームが同時に動くから。表示中のチームの印は、文字でなく目のマークだけでよいと利用者が言った。役割で選ばないのは、同じチームの SE・PG・QA が同じフォルダを書き換えて分けられないためで、利用者がこの案に同意した(2026-12-18)。
- 受け入れ条件 R14-1: 2つのチームが同時に書き換えているとき、選んだチームの書き換えだけに、エディタが飛ぶ。
- 受け入れ条件 R14-2: 表示中のチームの行の頭に、目のマークがいつも出る。
- 受け入れ条件 R14-3: VS Code で開いたフォルダの外のリポジトリ(LogiFee など)で動くチームも、選べば、その書き換えをエディタに表示できる。
- R14-3 のなぜ: このアカウントで動かしているチームなのだから、要るときに書き換えが見えないと困る。agent-config の作業を待つ間に、LogiFee で別のチームを動かすから(利用者、2026-12-18)。
- 受け入れ条件 R14-4: エディタに出すチームは、利用者が会話の画面で話しているチームに、ボタンを押さずに決まり、会話のタブを切り替えると、それに合わせて切り替わる。リポジトリやチームがいくつあっても(agent-config の A・B チーム、LogiFee の C チーム、ほかのリポジトリ)、同じ仕組みにする(利用者、2026-12-18)。
- 受け入れ条件 R14-5: 会話の画面と、コードが書き換わっていくエディタは、別の所に分かれて同時に見え、書き換えで開いたファイルが会話の画面を覆わない。
- R14-4・R14-5 のなぜ: 話している最中に、横で編集されていく様子が一緒に見えるのが大事だから。さっきまで話していた会話の画面が、開いたファイルで埋まると困るから(利用者、2026-12-18。確かめで、書き換えたファイルが会話のタブと同じ所に開いた)。「チーム」には、自分のアカウントで動くチームが全部見えないと困る、とも言った。
- 今分かっていること: File Change Follower 0.3.2 には、エディタに開くファイルを絞る設定 `fileChangeFollower.includePatterns`・`excludePatterns`・`respectGitignore` がある。

### 分けたタスク

#### VS Code でも、利用者を呼んでいるセッションを知らせる

- ゴール: VS Code でも、デスクトップアプリと同じように、PL などのセッションが利用者を呼んでいたら、利用者に知らせる。
- 要件(R16):
  - 要件: VS Code で動かしていても、PL などのセッションが利用者を呼んでいる(利用者待ちの)ときは、デスクトップアプリの一覧の印のように、利用者に知らせる。
  - 決定者: 利用者
  - なぜ: 今の Claude(デスクトップアプリ)と同じように、PL が利用者を呼んでいるなら、連絡してくれないと困るから。そうでないと、離席していたり、ほかのことをしていたりすると気づかないから(利用者、2026-12-18)。
  - 受け入れ条件 R16-1: VS Code で、セッションが利用者を待つと、利用者が会話を開かずにそれに気づける。
  - 受け入れ条件 R16-2: VS Code を見ていないとき(離席中・ほかのアプリで作業中)でも、利用者を待つセッションがあると気づける。

### 決まっていない問い

## 設計

### 調べたこと

File Change Follower 0.3.2 の配布物(`~/.vscode/extensions/damianedwards.file-change-follower-0.3.2/out/`)を、この PC で 2026-12-18 に読んだ。

1. エディタに開くかは、`vscode.workspace.asRelativePath(<ファイル>, false)` の相対パスを、`excludePatterns`(合えば開かない)・ルートの `.gitignore`(`respectGitignore` が true のとき)・`includePatterns`(どれかに合えば開く)の順に minimatch(`dot: true`)で照らして決める(`changeFollower.js` の `shouldFollowFile`)。書き換えたセッションは見ない。
2. 設定 `fileChangeFollower` が変わると、すぐ読み直す(`extension.js` の `onDidChangeConfiguration`)。
3. 有効にするコマンドは `fileChangeFollower.enable`。

### 調べたこと(R14-3〜R14-5 のため、2026-12-18)

Claude Code の拡張機能 2.1.352(`extension.js`・`webview/index.js`)・File Change Follower 0.3.2(`out/changeFollower.js`)・VS Code の API の公式の資料を読んだ。この PC の VS Code は 1.151.0。

4. File Change Follower は、`showTextDocument(document, { preview: false, preserveFocus: true })` で `viewColumn` を指定せずに開く(323行目)ので、会話のタブのあるグループに開いて会話を覆う。監視は文字列の glob の `createFileSystemWatcher('**/*')`(120行目)で、開いたフォルダの外は見ない。よって R14-3・R14-5 は File Change Follower の設定では満たせない。
5. 拡張機能は、`createFileSystemWatcher(new RelativePattern(Uri.file(<絶対パス>), '**/*'))` で、開いたフォルダの外も監視できる(VS Code 1.64 以降)。`showTextDocument(doc, { viewColumn: ViewColumn.Beside, preserveFocus: true, preview: true })` で、会話のタブの隣のグループに、会話から注意を移さずに開ける。
6. 会話のタブは、viewType が `claudeVSCodePanel` の webview(`Tab.input` は `TabInputWebview`。viewType は接頭辞付きで返ることがあるので末尾で比べる)。タブの名前は、セッションの名前(`--name` の custom-title、無ければ AI が付けた題など)で、25文字を超えると先頭の24文字に「…」が付き、同じ名前のタブには末尾に空白が足される。名前を変えると追従する。Claude Code の拡張機能は、今のタブのセッションの id を外に出さない(公開 API・コマンド・context key が無い)。
7. よって、前に出ている会話のタブのチームは、タブの名前(末尾の空白と「…」を除く)を、`claude agents --json` の `name` と前方一致で照らして決められる。SE・PG・QA は同じタスク名で始まるので、チームは決まるが、役割は見分けられない。タスク名が24文字を超え、先頭の24文字がほかのタスクと同じときは、決められない。デスクトップアプリのセッションのタブの名前は、確かめていない。

### ADR

- 0201-1 エディタに表示するチームは、チームの作業フォルダ(worktree)のパスで、File Change Follower が開くファイルを絞って選ぶ(提案)。

### 置くファイルと名前・データ

R5-1: 作って足すのは、0200 で作ったチームの一覧の拡張機能への、エディタに表示するチームを選ぶボタンだけ。File Change Follower に、一覧の行からエディタに開くフォルダを選ぶ手段が無いため。

- `claude/vscode-team-list/team_list.py`(PG): ノードに `follow` を足す(R14・ADR 0201-1)。
  - チームのノード(SE の行と、SE の無いタスクの見出し)は、チームのフォルダ(SE の行があれば SE の `cwd`、無ければ最初の PG・QA の `cwd`)。ただし、そのフォルダの要素の並びに、続いた `.claude`・`worktrees` が無ければ(リポジトリのフォルダそのもので、ほかのチームの書き換えと分けられない)、null。
  - ほかのノードは null。
- `claude/vscode-team-list/extension.js`・`package.json`(PG)(R14-1・ADR 0201-1):
  - `follow` のあるノードの `TreeItem.contextValue` を `team` にし、その行の右に目のボタン(`$(eye)`、`view/item/context` の `inline`)「このチームの書き換えを表示する」(`agentConfigTeamList.follow`)を出す。
  - 押すと、`vscode.workspace.asRelativePath(vscode.Uri.file(follow), false)` の `\` を `/` にした `<相対パス>` で、ワークスペースの設定(`ConfigurationTarget.Workspace`)の `fileChangeFollower.includePatterns` を `["<相対パス>/**"]` にし、`fileChangeFollower.enable` を実行して、一覧を読み直す。
  - `<相対パス>` が絶対パスのまま(VS Code で開いたフォルダの外)なら、設定を変えずに「開いたフォルダの外のチームは表示できません。そのリポジトリを VS Code で開いてください」を出す。`fileChangeFollower.enable` が無ければ、「File Change Follower が入っていません」を出す。
  - 一覧の見出しに、ボタン(`$(eye)`)「全部のチームの書き換えを表示する」(`agentConfigTeamList.followAll`)を出す。押すと、ワークスペースの設定の `fileChangeFollower.includePatterns` を消し(`undefined`)、一覧を読み直す。
  - 描くとき、ワークスペースの設定の `fileChangeFollower.includePatterns` が、そのノードの `["<相対パス>/**"]` と同じなら、行の頭に目のマーク(`TreeItem.iconPath` を `new vscode.ThemeIcon("eye")`)を出す(R14-2)。
  - ボタンは、VS Code で開いたフォルダの `.vscode/settings.json` を作るか書き換える。そのファイルを git で管理しているリポジトリでは、コミットしていない変更が残る(開いたフォルダからの相対パスの絞り込みは、ワークスペースの設定にしか置けないため。ADR 0201-1 の捨てた案3)。
  - 両方のコマンドは、コマンドパレットに出さない(`when: false`)。
- `docs/specs/team_list.py.md`(SE): 上の振る舞いを足す。
- `claude/skills/task-team-lead/vscode.md` 5行目(SE): 利用者に伝える1行に、「SE の行の目のボタンで、そのチームの書き換えだけをエディタに表示できる」を足し、行の末尾に ADR 0201-1 を足す(R14)。
- `README.md` 63行目(SE): 「…チームの一覧を出し、書き換えをエディタに表示するチームを選ぶ」にする。

### 手順

1. SE が、ADR 0201-1・仕様・vscode.md・README を書いてコミットする(R14)。
2. PG が、`team_list.py`・`extension.js`・`package.json`・テストを直し、small のテストと lint を通す(R14-1)。
3. 利用者と、VS Code で次を確かめる(R14-1)。結果は「実装」の節に書く。
   - `install_team_list.py` で入れ直し、ウィンドウを読み直すと、SE の行にマウスを乗せると、右に目のボタンが出る。
   - 2つのタスクの worktree で、ファイルを交互に書き換える(PL か SE が `.claude/worktrees/<名前>/` の下の試しのファイルを書き換えてよい)。片方の SE の目のボタンを押すと、その SE の行の頭に目のマークが出て、そのチームの書き換えだけにエディタが飛ぶ。もう片方に替えると、飛ぶ先も替わる。
   - 見出しの目のボタンを押すと、両方の書き換えに飛ぶ。
   - 試しのファイルを消し、`.vscode/settings.json` を元に戻す。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| `tests/test_team_list.py`: SE の行の `follow` は SE の `cwd`、SE の無いタスクの見出しは最初の PG・QA の `cwd`、ほかのノードは null | small | R14-1 |
| `tests/test_team_list.py`: チームのフォルダが worktree でない(リポジトリのフォルダそのもの)なら `follow` は null(`\` 区切りと `/` 区切りの両方) | small | R14-1 |

### サブタスクの前提

## 実装

サブタスク2(手順2)。`team_list.py` のノードに `follow` を足し(`follow_folder`)、`extension.js`・`package.json` に目のボタン2つと、表示中の行の目のマーク(`iconPath`)を足した。

- 実行: `python -m unittest discover -s tests -p "*test_*.py"`(small と medium)216 件、すべて成功。追加した small は `tests/test_team_list.py` の 追うチームのフォルダ 3件(設計のテスト一覧の2行ぶん)。
- lint: `python scripts/lint.py` 成功(重複 0)。`node --check extension.js` も成功。
- 設計との差: なし。`fileChangeFollower.enable` が無いときは、設定を書き換える前に確かめて「File Change Follower が入っていません」を出す(設計は順を決めていない)。
- 手順3(VS Code での確かめ)は、まだしていない。

### 利用者と確かめた結果(手順3・途中)

2026-12-18、この PC の VS Code で、0201 のチームと試しのチーム probe-0201(worktree `probe-0201`)を並べて確かめた。

- 行の目のボタンで、開いたフォルダの `.vscode/settings.json` に、そのチームの絞り込みが入り、その行の頭に目のマークが出た。見出しの目のボタンで、絞り込みが消えた。作りは設計どおりに動いた。
- 利用者は、使い方が分からないと言った。分からなかった所: 見出しの目を押しても画面が変わらない(押したことが分からない)・同じ行の目を何度押しても解除されない・LogiFee(開いたフォルダの外)の SE の行にも目のボタンが出るのに押すと「表示できません」になる・File Change Follower(下の帯の目)が切れていると、行の目を押しても何も起きない。
- 絞り込みが効いて、選んだチームのファイルだけが開くか(R14-1)は、まだ見分けられていない(前の確かめで開いたタブが残っていたため)。

## レビュー

- [ ] Nit: 設計の承認(a76f077)の後に、「設計への問い」を通らずに、設計の節の「調べたこと」1・3、ADR の行、R5-1 の行、開いたフォルダの外のときの文(「追えません」→「表示できません」)が、「追う」から「表示する」への言い換えで変わった。意味は変わっておらず、実装はその文に合っている。あわせて、設計の ADR の行が「(提案)」のままで、ADR 0201-1 は「採用」。
