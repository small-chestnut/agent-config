# 0203-vscode-team-missing-pl VS Code のチーム表示に、プロセスの止まった会話(会話を消した後の agent-config PL など)が出ない

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. 原因を確かめる(完了条件: 一覧から消えた理由が、測った結果で言える)
- [x] 2. 設計レビュー(依存: 1)(完了条件: QA が設計を承認する)
- [x] 3. プロセスの止まった会話がチーム表示に出る(依存: 2)(完了条件: テスト一覧のテストが通り、手順4の確かめで、止まった会話の行が出る)

## ゴール

デスクトップアプリのサイドバーにある会話が、プロセスが止まっていても、VS Code の「チーム」表示に出る。

範囲外: 名前が小文字の空の会話(`logifee-0f` など)を一覧から除くこと・ピン留めとサイドバーのグループをデスクトップアプリの印から読むこと。

## 要件

### R1 プロセスの止まった会話も出す

- 要件: デスクトップアプリのサイドバーにある(アーカイブしていない)会話は、プロセスが止まっていても、今の名前の規則どおりの場所に出る。
- 決定者: Claude
- なぜ: 利用者が、デスクトップアプリにある agent-config PL が VS Code に無いと指摘した。VS Code の環境は、デスクトップアプリの機能と使い勝手を一切落とさない(ADR 0201-5)。
- 受け入れ条件 R1-1: プロセスの無い、アーカイブしていない会話の行が、名前の規則どおりの場所(PL ならリポジトリの見出しの下)に出る。
- 受け入れ条件 R1-2: アーカイブした会話は出ない。
- 受け入れ条件 R1-3: 動いている会話の無いデスクトップアプリ(ほかのアカウント)の会話は出ない。動いている会話がどこにも無ければ、会話を最も最近使ったアプリの会話を出す。
- 受け入れ条件 R1-4: プロセスの止まった会話の点は、動いていて待っている会話と同じ(既読でなければ青、ほかは無し)。

### R2 プロセスの止まった会話を押したとき

- 要件: プロセスの止まった会話は、押すと、動いている会話と同じに VS Code で開く。会話を消した後にまだ話しかけていない会話は、開く会話が無いので、押すとそのことを出す。
- 決定者: Claude
- なぜ: 一覧の行を押して会話を開けるのは、今の一覧の使い方(ADR 0200-1)。
- 受け入れ条件 R2-1: プロセスの止まった会話の行を押すと、その会話の記録の `sessionId` で会話のタブが開く。
- 受け入れ条件 R2-2: 会話を消した後にまだ話しかけていない会話の行を押すと、「この会話は、消した後にまだ話しかけていません。デスクトップアプリで話しかけてください」と出て、何も開かない。

### R3 保存ファイルが読めなくても止まらない

- 要件: デスクトップアプリの保存ファイルが無い・読めない・形が違うときは、今までどおり、動いている会話だけで一覧を出す。
- 決定者: Claude
- なぜ: 保存ファイルは公開された形式でなく、デスクトップアプリの更新で変わりうる(ADR 0203-1)。
- 受け入れ条件 R3-1: 保存ファイルが読めないとき、一覧は `claude agents --json` の行だけで出て、`error` にならない。

### 分けたタスク

### 決まっていない問い

## 設計

### ADR

- 0203-1(採用): プロセスの止まった会話を、デスクトップアプリの保存ファイルから足す。
- 集めた番号: 0200-1・0200-2・0201-3・0201-5・0201-6(読んだ。0200-1 の前提3 は動いている会話だけの話で、この決定と食い違わない)。

### 置くファイルと名前・データ

- 新しいファイル `claude/vscode-team-list/desktop_sessions.py`(R1・R3。ADR 0203-1):
  - `desktop_roots(run=...) -> list[str]`: 動いているデスクトップアプリのユーザーデータのフォルダ。動いているプロセスのコマンドラインから `--user-data-dir=<値>`(値は `"` で囲まれていてもよい)を集め、重ねずに返す。Windows は `powershell -NoProfile -Command "(Get-CimInstance Win32_Process -Filter \"name='claude.exe'\").CommandLine"`、ほかは `ps -axo command=`。動かせない・30 秒で終わらないときは空。
  - `read_stores(roots) -> list[list[Record]]`: `<root>/claude-code-sessions/*/*/` のフォルダごとに、そのフォルダの Record の並びを返す(1フォルダが1つの並び)。各フォルダで、`archived-sessions.idx`(`{"v":1,"archived":[<local の id>...]}`。無い・読めなければ空)に無い `local_*.json` だけを読み(アーカイブした会話のファイルは開かない)、`isArchived` が真でないものを `Record` にする。読めないファイルは飛ばす。
  - `Record`: `id`(保存ファイルの名前の `local_…`)・`title`(無ければ空)・`cwd`・`cli`(`cliSessionId`。会話を消した後にまだ話しかけていなければ None)・`last`(`lastActivityAt`。無ければ 0)。まだ話しかけていないのは、`cliSessionId` が無いか、`priorCliSessionLeftAt` のキーにあるとき(2026-12-18 にこの PC で、消した直後の PL の保存ファイルの `clearHistory.current` に `cliSessionId` が無いことから)。`cwd` の無いものは捨てる。
  - `choose(stores, live_ids) -> list[Record]`: `cli` が `live_ids`(`claude agents --json` の `sessionId`)にある Record を持つフォルダ(`read_stores` の並びの1つ)の全部の Record。そのフォルダが無ければ、`last` の最も大きい Record を持つ1つのフォルダの Record。Record が1つも無ければ空。(R1-3)
  - `read_desktop(live_ids) -> list[Record]`: 上の3つをつなぐ。どこで例外が出ても空を返す。(R3-1)
- `team_list.py`(R1・R2):
  - `build_tree` に引数 `desktop: list = ()` を足し、`prepare` の前に、`desktop` の Record のうち、`cli` が `claude agents --json` のどの `sessionId` にも無いものを、行 `{"sessionId": <cli か、None なら "desktop:" と保存ファイルの local の id>, "cwd": <cwd>, "name": <title>, "kind": "interactive", "status": "idle", "openable": <cli が None でない>}` にして、`claude agents --json` の行の後ろに足す。
  - `read_updated` は、`sessionId` が `desktop:` で始まる行に None を返す(今の `SESSION_ID` の正規表現で `:` を弾くので、変えなくてよい)。
  - 会話の行のノードに `"openable"`(行の `openable`。無ければ真)を足す。見出しは真。
  - `main(argv, run=run_claude, desktop=read_desktop)` にし、`fetch_agents` の後に `desktop(<その sessionId の集まり>)` を読み、`build_tree` に渡す。`tests/test_team_list.py` の `main` を呼ぶテスト(`run_main`・`test_引数のフォルダが無くても動き_nodesを出す`・`test_引数が多ければ…`)は、`desktop=lambda ids: []` を渡す形に直す(この PC のプロセスと保存ファイルを読まず、small のまま)。
- `extension.js`(R2-2): 会話の行を押したとき、ノードの `openable` が偽なら、`vscode.window.showInformationMessage("この会話は、消した後にまだ話しかけていません。デスクトップアプリで話しかけてください")` を出し、開かず、フォルダも入れ替えない。行を押したときの処理の入口に足す。
- `install_team_list.py`(R1): `SOURCES` に `desktop_sessions.py` を足す。仕様 `docs/specs/install_team_list.py.md` の6行目のファイルの並びと、`tests/medium_test_install_team_list.py` の34行目のファイルの並びにも足す(足さないと、入れ直した拡張機能で `team_list.py` が import で落ちる)。
- 仕様 `docs/specs/team_list.py.md`: 設計のコミットで直した(「動いている会話と、プロセスの止まった会話」の行・`openable` の行)。

### 手順

1. テスト一覧のテストを先に書き、上の形で実装する。(R1・R2・R3)
2. `python -m unittest tests/test_team_list.py tests/test_desktop_sessions.py tests/medium_test_desktop_sessions.py tests/medium_test_team_list.py` と lint を通す。
3. `python claude/vscode-team-list/install_team_list.py` で拡張機能を入れ直す(今の入れ方。VS Code のウィンドウの読み直しを利用者に頼む)。
4. 確かめ(R1-1・R1-3): この PC で `python -X utf8 claude/vscode-team-list/team_list.py` を走らせ、`claude agents --json` に無いがサイドバーにある会話(その時点のもの。無ければ、利用者に、使っていない会話を1つ選んでもらい、デスクトップアプリでその会話のプロセスが止まるのを待つ)の行が出て、別のアカウントの古い会話(`Monthly driver audit` など)が出ないことを、出力で確かめ、チケットの「実装」の節に結果を書く。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| test_desktop_sessions: コマンドラインから user-data-dir を集め、引用符を外し、重ねない | small | R1-3 |
| test_desktop_sessions: プロセスを読めなければ空 | small | R3-1 |
| test_desktop_sessions: 動いている会話を持つフォルダの Record を全部返し、ほかのフォルダは返さない | small | R1-3 |
| test_desktop_sessions: 動いている会話がどこにも無ければ、last の最も大きいフォルダだけ | small | R1-3 |
| test_desktop_sessions: cliSessionId が無いか priorCliSessionLeftAt にあれば cli は None | small | R2-2 |
| medium_test_desktop_sessions: archived-sessions.idx にある会話と isArchived の会話を読まない | medium | R1-2 |
| medium_test_desktop_sessions: 壊れたファイル・無い idx・無いフォルダでも例外を出さない | medium | R3-1 |
| test_team_list: 動いていない保存ファイルの会話を、名前の規則どおりの場所に足し、点は idle | small | R1-1・R1-4 |
| test_team_list: claude agents に同じ sessionId があれば、保存ファイルの会話を足さない | small | R1-1 |
| test_team_list: まだ話しかけていない会話は、desktop: の id で openable が偽、updatedAt は null | small | R2-2 |
| test_team_list: 保存ファイルの会話が無くても、今までと同じツリー | small | R3-1 |
| test_team_list: main は desktop で渡した関数を、claude agents の sessionId の集まりで呼ぶ | small | R1-1 |
| medium_test_install_team_list: 入れた拡張機能に desktop_sessions.py がある(今のテストの並びに足す) | medium | R1-1 |

### サブタスクの前提

## 実装

実装済み(コミット b5cbeed)。設計どおり。設計と違う所は、`choose` が、動いている会話を持つフォルダが2つ以上あれば、その全部の Record を返す点(設計は1つ。1つの Record の並びで足りるときと結果は同じ)。

- 作ったもの: `desktop_sessions.py`(新)・`team_list.py`(`build_tree` の `desktop`・`main` の `desktop`)・`extension.js`(`openable` が偽の行を押したときの案内)・`install_team_list.py` の `SOURCES`。
- テスト: テスト一覧の13件を、`tests/test_desktop_sessions.py`・`tests/medium_test_desktop_sessions.py`・`tests/test_team_list.py`・`tests/medium_test_install_team_list.py` に書いた。ほかに、足した行の `openable` が真のとき・足した会話がタブの辞書に入るとき・`read_desktop` が動いている会話のあるフォルダを返すときのテストを足した。
- 実行: `python -m unittest discover -s tests -p "*test_*.py"` は 292 件すべて成功。`python scripts/lint.py` は指摘 0 件。
- 手順4の確かめ(この PC で `python -X utf8 claude/vscode-team-list/team_list.py` を走らせた結果):
  - R1-3: ほかのアカウントの `Roaming\Claude` の会話(`Monthly driver audit` など)は出ない。出たのは動いているデスクトップアプリ(`claude-multi` の Claude-sdtrans)の会話だけ。
  - R1-1・R2-2: 利用者の言葉(「適当な会話作ったら？」)で、確かめ用の会話 `0203 確かめ用の会話` を作り、会話を消して(プロセスが止まり、`cliSessionId` が無くなる)から走らせた。`agent-config` の PL の下に、`0203 確かめ用の会話`(`sessionId` は `desktop:local_5b6691de…`・点は `idle`・`openable` は偽)の行が出た。
  - R1-2: その会話をアーカイブした後に走らせると、行は出なかった。確かめ用の会話は、これで片付けた(アーカイブ済み)。
  - 確かめていない所: R2-1(プロセスが止まっていて、まだ `cliSessionId` を持つ会話の行を押して開くこと)は、この PC で止まった会話を作れず、動かしていない(`extension.js` の変更は、`openable` が偽の行だけを先に返す分岐で、`openable` が真か無ければ今までと同じ道を通る)。VS Code のウィンドウを読み直した後の画面は、見ていない。
- 実装レビューの指摘の直し(2件): Windows のコマンドの先頭に `[Console]::OutputEncoding = [System.Text.Encoding]::UTF8;` を足し(足さないと、この PC で日本語のパスが化けるのを確かめた)、`--user-data-dir` の引用符の無い値は、次の引数(`--` か `/` で始まる)か行の終わりまでにした。テストを3件足した(日本語のコマンドラインと空白を含む `ps` の出力が small、PowerShell の日本語の出力が medium)。`python -m unittest discover -s tests -p "*test_*.py"` は 295 件すべて成功、lint は指摘 0 件。Nit(`choose` の「全部」)は、実装のとおりにする。
- 手順3: 利用者の許可を得て、拡張機能を入れ直した(`agent-config.team-list@1.0.894798740`)。VS Code のウィンドウの読み直しは、利用者に頼んだまま。

## レビュー

- [x] `desktop_sessions.py` の `run_command` が PowerShell の出力を UTF-8 で読むが、Windows PowerShell 5.1 はリダイレクトした出力をコンソールのコードページ(この PC は cp932)で書く。この PC で `'C:\ユーザー\テスト'` を出させて読むと文字化けした。ユーザー名か `--user-data-dir` に日本語を含む PC では、フォルダが見つからず、止まった会話が出ない(R1-1)。
- [x] `USER_DATA_DIR` の引用符の無い値 `(\S+)` は空白で切れるが、`ps -axo command=` は引数を引用符で囲まずに出す。macOS の既定のフォルダ `~/Library/Application Support/Claude` は空白を含み、止まった会話が出ない(R1-1)。
- [ ] Nit: 設計の `choose` の「動いている会話の…ある Record を持つフォルダ」が、1つとも全部とも読める(PG は1つと読んだ)。実装の「全部」が R1-3 と仕様に合う。
