# 0200-vscode-session-list 左のセッションの一覧に、話す相手だけを並べる

ステータス: 実装レビュー中
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. VS Code の Sessions の一覧に、worktree のセッションとアーカイブの印を付けたセッションがどう出るかを試す(完了条件: 試した結果が設計の節にある)
- [x] 2. 自作のチームの一覧の設計を書く(依存: 1)(完了条件: 設計の節が書かれ、PL に設計レビューを頼んだ)
- [x] 3. チームの一覧の拡張機能を作る(依存: 2)(完了条件: 設計のテストが通る)
- [x] 4. チームの一覧を、PL の下に SE、SE の下に PG・QA を畳む形に作り直す(依存: 3)(完了条件: 設計のテストが通る)
- [ ] 5. 2つのチームを回して、一番上に PL が出て、PL の下に各 SE、SE の下に PG・QA が畳まれるのを確かめる(依存: 4)(完了条件: 利用者と確かめた結果が「実装」の節にある)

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

### R15 チームの一覧は、自作の拡張機能で VS Code の左に出す

- 要件: R10 の一覧は、Claude Code の拡張機能の Sessions の一覧でなく、自作の小さな VS Code の拡張機能で、左に出す(`0200-vscode-session-list/team-list.svg`)。一番上に、いくつものリポジトリの PL が並び、PL を開くと同じリポジトリの SE が、SE を開くとそのタスクの PG・QA が並ぶ。一覧は動いているセッションから自動で作り、行を押すと、そのセッションの会話のタブが開く。元の Sessions の一覧は残る。
- 決定者: 利用者
- なぜ: 元の Sessions の一覧は、外から分けたり畳んだりする手段が無い(設計の「試した結果」4)ため、R5 の「既にあるもので済まない所だけ作る」に当たる。並びは、いくつものリポジトリで作業することもあるので、一番上に PL を並べ、PL の下に SE、SE の下に PG・QA を置きたいと利用者が言った。
- 受け入れ条件 R15-1: 自作の一覧で行を押すと、そのセッションの会話のタブが VS Code に開く。
- 受け入れ条件 R15-2: 2つのリポジトリで PL が動いているとき、一番上に2つの PL が並び、PL を開くとそのリポジトリの SE が、SE を開くとそのタスクの PG・QA が並ぶ。

### 分けたタスク

### 決まっていない問い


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
5. `claude agents --json` の行の欄は `cwd`・`kind`・`name`・`pid`・`sessionId`・`startedAt`・`status` だけで、どのセッションが始めたか(親)の欄は無い。デスクトップアプリで動くほかのリポジトリ(LogiFee)の PL と会話も出る(2026-12-18 にこの PC で読んだ)。よって、SE を置く PL は、同じリポジトリかで決める。

### ADR

- 0200-1 VS Code のチームの一覧は、プラグインに入れた自作の拡張機能で、左に出す(採用)。
- 0200-2 チームの一覧は、リポジトリごとの PL の下に SE、SE の下に PG・QA を畳む(提案。0200-1 の並びを置き換える)。

### 置くファイルと名前・データ

R5-1: 作って足すのは、この拡張機能だけ。既にある一覧で済まない理由は、ADR 0200-1 の前提1・2。

新しいモジュール `claude/vscode-team-list/`(プラグインに入り、`scripts/build_plugin.py` がそのまま写す)。

- `team_list.py`(PG): `python team_list.py [<VS Code で開いた1つ目のフォルダ>]` で、`claude agents --json` を読み、一覧に出すツリーをそのまま JSON にして標準出力に出す(R10・R15)。並びの分かれ道は全部ここに置き、small のテストで確かめる。`extension.js` は、受け取ったツリーを描くだけにする。並びを決める関数に、ADR 0200-2 の番号をコメントで付ける。
  - 引数のフォルダで行を捨てない(いくつものリポジトリの PL を出すため。R15-2)。引数は、そのフォルダを含むリポジトリを開いた状態にするためだけに使い、無くてもよい。
  - 行のリポジトリは、`cwd` を区切り(`\` と `/` のどちらも)で分けた要素の並びに、続いた `.claude`・`worktrees` があれば、その前までの要素をつないだパス、無ければ `cwd` そのもの。Windows では大文字と小文字を区別しない。名前は、そのパスの最後のフォルダ名。
  - 名前が `^(?P<task>.+) (?P<role>SE|PG|QA)$` に合う行はチームの一員。合わない行のうち、名前に `PL` を含む行は PL、ほかは「ほかの会話」に入れる。チームは、リポジトリとタスク名の組でまとめる。
  - 同じ `sessionId` の行が2つあれば(バックグラウンドの行と、会話の画面が引き取った後の行)、`kind` が `interactive` の行を残す。
  - チケットは、SE の行があれば SE の `cwd`、無ければそのリポジトリのパスの下の `docs/tasks/<task>.md`、無ければ `docs/tasks/????-<task>.md` に1つだけ合うファイルとし、そこから、「ステータス: 」と「利用者待ち: 」の行の値を読む。利用者待ちの値は、`[...](...)` のリンクを除き、「なし」なら空にする。どちらも無ければ空。
  - 出力: `{"nodes": [<ノード>]}`。<ノード> は `{"id", "label", "description", "tooltip", "sessionId", "expand", "children": [<ノード>]}`。`sessionId` は、押すと会話のタブを開く行なら その id、見出しなら null。`expand` は `"expanded"`・`"collapsed"`・`"none"`(子が無い)。`id` は、行なら `sessionId` から、見出しなら リポジトリのパスとタスク名から作り、作り直しても変わらない(利用者が開閉した状態を保つため)。
  - 並び(`team-list.svg`。R15-2):
    - 一番上は、PL かチームの一員の行があるリポジトリごとに1つ。引数のフォルダを含むリポジトリを先に、ほかは名前の順。PL が1つのリポジトリは PL の行で、PL が0か2つ以上のリポジトリは、リポジトリの名前の見出しで、その下の先頭に PL の行を並べる。引数のフォルダを含むリポジトリは開いた状態、ほかは畳んだ状態。
    - その下に、タスクの名前の順に、SE の行(PG・QA があれば畳んだ状態で、その下に PG・QA の行。無ければ子なし)。SE の無いタスクは、タスク名の見出し(畳んだ状態)の下に PG・QA の行。最後に、そのリポジトリの「ほかの会話」の行があれば、畳んだ「ほかの会話(<数>)」の見出しの下に、その行。
    - 最後に、PL もチームの一員も無いリポジトリの行があれば、畳んだ「ほかの会話(<数>)」の見出しの下に、その行。
  - 説明: PL の行は状態(`idle` は「待機中」、`busy` は「動作中」、ほかはその値)で、そのリポジトリに利用者待ちのタスクがあれば「 · 利用者待ち <数>」を足す(PL を畳んでいても気づけるため)。SE の行は、利用者待ちがあれば「利用者待ち」、無ければチケットのステータス。ほかは空。
  - ツールチップ: 行の名前。SE の行で利用者待ちがあれば「利用者待ち: <文>」の行を、`kind` が `background` の行には「バックグラウンドで動いています。PL が止めるまで、会話の画面からは送れません」の行を足す(ADR 0197-1 の前提3)。見出しは空。
  - `claude` が無いか失敗したら、`{"error": "<1行の理由>"}` を出して終了コード 0 で終える(一覧に理由を出すため)。
- `extension.js`・`package.json`・`resources/team.svg`(PG): VS Code の拡張機能(id `agent-config.team-list`、表示名「チーム」)。TypeScript とビルドは使わず、JavaScript だけで書く(R15)。
  - アクティビティバーに「チーム」を足し、ツリービューを1つ出す。ツリービューが見えている間だけ5秒ごとに(`TreeView.visible` と `onDidChangeVisibility`)、と見出しの更新ボタンで、拡張機能のフォルダの `team_list.py` を、`python`(無ければ `python3`)で、VS Code で開いた1つ目のフォルダを引数にして(開いていなければ引数なしで)走らせ、出力の `nodes` を、そのまま `TreeItem` にして描く。並びを決める分かれ道は持たない。`error` なら、その1行だけを出す。
  - `sessionId` のあるノードを押すと、`vscode.env.openExternal` で `vscode://anthropic.claude-code/open?session=<sessionId>` を開く(R15-1)。開閉は行の頭の ▸ でする。
- `install_team_list.py`(PG): `package.json`・`extension.js`・`team_list.py`・`resources/` の中身の SHA-256 の先頭8桁を16進数として読んだ整数 `<n>` で、版を `1.0.<n>` に決め、Python の `zipfile` で `.vsix`(`extension.vsixmanifest`・`[Content_Types].xml`・`extension/` の下のファイル。`extension/package.json` の `version` はこの版に書き換える)を一時フォルダに作り、`code --list-extensions --show-versions` に `agent-config.team-list@1.0.<n>` が無いときだけ `code --install-extension <vsix> --force` で入れる。入れたら「チームの一覧の拡張機能を入れました」、入っていたら「チームの一覧の拡張機能は入っています」を1行出す。`code` が無ければ、その旨を1行出して終了コード 1。
- 中身から版を決めるので、`claude/vscode-team-list/` の下を変えたら、次に PL が走らせたときに入れ直される。版を手で上げる規則は置かない。
- `docs/specs/team_list.py.md`(SE): 上の振る舞いの仕様。この設計のコミットで、並びの変更を書く。`docs/specs/install_team_list.py.md` は変えない。
- `claude/skills/task-team-lead/vscode.md`(SE): 次の行を足す(R10・R15)。
  「- PL は、VS Code の中で動くときの最初のターンで、`python <このファイルのあるフォルダ>/../../vscode-team-list/install_team_list.py` を走らせ、「入れました」と出たら、VS Code のウィンドウを読み直して左の「チーム」を開けば、リポジトリごとの PL の下に SE が並ぶと、利用者に1行で伝える。(ADR 0200-1・0200-2)」
- `README.md`(SE): task-team の表に「VS Code の左に、リポジトリごとの PL の下に SE、SE の下に PG・QA を畳んだチームの一覧を出す | [vscode-team-list](claude/vscode-team-list/)」の行を足す。

### 手順

1. SE が、vscode.md の行と README の行を書いてコミットする(R10・R15)。済み。並びの変更で、両方の行と仕様を直す(R15-2)。
2. PG が、`team_list.py`・`install_team_list.py`・拡張機能の3つのファイル・仕様・テストを書き、small のテストと lint を通す(R10-1・R15-1)。済み。並びの変更で、`team_list.py`・`extension.js`・テストを作り直す(R15-2)。
3. 利用者と、VS Code で次を確かめる(R10-1・R15-1・R15-2)。結果は「実装」の節に書く。
   - `install_team_list.py` で入れて、ウィンドウを読み直すと、左に「チーム」が出る。
   - 一番上に、agent-config の PL と、デスクトップアプリで動くほかのリポジトリ(LogiFee)の PL が並ぶ。agent-config の PL を開くと、2つのタスクの SE が並び、SE を開くと PG・QA が並ぶ。
   - SE の行を押すと、その SE の会話のタブが開く。worktree の中の SE でも、このウィンドウに開く。
   - 並びの分かれ道は small のテストで確かめるので、画面では、`extension.js` がツリーをそのまま描くことだけを見る。
   - ほかのリポジトリの PL の行を押して、会話のタブが開くか(開いたフォルダの外の会話を、拡張機能が開けるかは調べていない)。開かなければ、どうするかを利用者に聞く。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| `tests/test_team_list.py`: 名前で PL・SE・PG・QA・ほかの会話に分け、リポジトリとタスクの組ごとにまとめる | small | R10-1・R15-2 |
| `tests/test_team_list.py`: `\` 区切りと `/` 区切りの worktree の `cwd` の行を、本体のリポジトリの PL の下にまとめる(大文字と小文字を区別しない) | small | R15-2 |
| `tests/test_team_list.py`: 並びの分かれ道(PL が1つなら PL の行・0か2つ以上ならリポジトリの見出し・SE の無いタスクの見出し・引数のフォルダのリポジトリだけ開いて先頭・PL もチームも無いリポジトリの行は一番下の「ほかの会話」・PG・QA の無い SE は子なし) | small | R15-2 |
| `tests/test_team_list.py`: 説明とツールチップ(PL の状態と利用者待ちの数・SE の利用者待ちとステータス・バックグラウンドの行)と、作り直しても変わらない `id` | small | R10-1・R15-2 |
| `tests/test_team_list.py`: 同じ `sessionId` の2行は `interactive` の行を残す | small | R10-1 |
| `tests/test_team_list.py`: `claude` が失敗したら `error` を出す | small | R10-1 |
| `tests/medium_test_team_list.py`: SE の `cwd`、SE が無ければリポジトリのパスのチケットから、ステータスと利用者待ち(リンクを除く・「なし」は空)を読む | medium | R10-1 |
| 消す: `tests/test_team_list.py` の、`cwd` が引数のフォルダの外の行を捨てるテスト | - | - |
| `tests/medium_test_install_team_list.py`: 作った `.vsix` に、マニフェスト(id と中身から決めた版)と `extension/` の下の4種のファイルが入り、中身を変えると版が変わる | medium | R15-1 |
| `tests/test_install_team_list.py`: 同じ版が入っていれば `code --install-extension` を呼ばない | small | R15-1 |

### サブタスクの前提

## 実装

手順2(PG の分)を、並びの変更で作り直した。コミット f1a2383(前の実装は 5c0b622)。vscode.md・README・`team_list.py.md` の仕様は SE の分で、触っていない。

作り直したもの(`claude/vscode-team-list/`):

- `team_list.py`: 並びの分かれ道を全部ここに置き、描くツリー `{"nodes": [...]}` を出す。引数のフォルダで行を捨てず、引数は無くてもよい。
- `extension.js`: 出力の `nodes` を `TreeItem` にして描くだけ。並びの分かれ道は持たない。
- `install_team_list.py`・`package.json`・`resources/team.svg` は変えていない。

テスト(設計のテスト一覧のとおり。フォルダの外の行を捨てるテストは消した):

- `tests/test_team_list.py`(small、26件)・`tests/medium_test_team_list.py`(medium、8件)・`tests/test_install_team_list.py`(small、3件)・`tests/medium_test_install_team_list.py`(medium、6件)。

実行した結果(この PC、2026-12-18):

- `python -m unittest discover -s tests -p "*test_*.py"`: 213件が通った。
- `python scripts/lint.py`: ruff も jscpd も指摘なし。

テストを置かない所は、動かして確かめた。

- `team_list.py` を、この PC の `claude agents --json` で動かした。agent-config のフォルダを引数にすると、agent-config の PL が先で開いた状態、その下に SE(その下に PG・QA)と「ほかの会話(1)」が並び、続いて LogiFee の PL(畳んだ状態、下に「ほかの会話(3)」)が並んだ。
- `extension.js` を、偽の `vscode` モジュール(一時フォルダ)で動かし、同じ並びをそのまま描くことと、行を押す操作で `vscode://anthropic.claude-code/open?session=<id>` を開くことを確かめた。

まだ確かめていない所は、設計の手順3(利用者と VS Code で確かめる)。本物の VS Code で、左に「チーム」が出ること・開閉・行を押して会話のタブが開くこと(worktree の中の SE と、ほかのリポジトリの PL を含む)・5秒ごとの更新は、まだ見ていない。

設計に書かれていなくて、決めた所(前の実装から変えていないものは除く):

- リポジトリのパスは、`cwd` の区切りが `\` を含めば `\` で、含まなければ `/` でつなぐ。同じリポジトリかは、区切りに関わらず要素で比べる。
- PL が2つ以上のリポジトリでは、見出しの下の PL の行すべてに、「 · 利用者待ち <数>」を足す。
- 「ほかの会話」の一番下のものは、リポジトリの名前の順に、行を並べる。
- `extension.js` から、行ごとの絵と、「フォルダを開くと、チームが並びます」の行を外した(`nodes` に無く、仕様にも無いため)。フォルダを開いていなければ、引数なしで `team_list.py` を動かし、そのまま描く。
- 前の実装から続けて決めている所: 同じタスクに SE が2つあれば最初が SE・ほかは畳む側、`sessionId` か `cwd` の無い行は捨てる、30秒で `error`、`code` が無いときの1行は標準エラー。

## レビュー

- [x] 「置くファイルと名前・データ」の行のリポジトリ(仕様 `team_list.py.md` も): `cwd` を正規化してから `.claude/worktrees/` の前までとあるが、Windows で正規化すると区切りは `\` になる(`claude agents --json` の `cwd` も `C:\...\.claude\worktrees\...`)。書かれたとおりの文字列で探すと当たらず、worktree の SE が agent-config の PL の下でなく、PL の無い別のリポジトリ(`local-setup-0626a7` など)の見出しの下に出る。テスト一覧にも、`\` 区切りの `cwd` のテストが無い。
- [x] 「テスト一覧」と「手順」3: R15-2 で増えた並びの分かれ道(リポジトリの PL が1つなら PL の行、0か2つ以上ならリポジトリ名の見出し・SE の無いタスクの見出し・`current` だけ開く・PL の説明の利用者待ちの数)は、全部 `extension.js` にあり、テストが無い。手順3で確かめるのも PL が1つのリポジトリだけ。壊れるリスクのある分かれ道が、テストでも確かめでも通らない(全体の CLAUDE.md のリスクベースドテスト)。
- [x] Nit: モックアップ `team-list.svg` の agent-config PL の説明が「待機中」だけで、設計の「 · 利用者待ち <数>」(SE が利用者待ちなので「待機中 · 利用者待ち 1」)と違う。
- [x] Nit: ADR 0200-2 の番号を、コードのどこ(並びを決める所)に付けるかが設計に無い。
