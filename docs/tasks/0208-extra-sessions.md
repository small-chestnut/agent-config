# 0208-extra-sessions VS Code の「チーム」の一覧に、デスクトップアプリに無い会話まで出る

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. 余分な会話が出る原因を突き止め、直し方を決める(完了条件: 画像の余分な行の出どころが、保存ファイルか動いているプロセスで説明できる)
- [x] 2. 「チーム」の一覧から、デスクトップアプリに無い会話が消える(依存: 1)(完了条件: この PC で、一覧の会話が R1〜R3 の受け入れ条件に合う)

## ゴール

VS Code の「チーム」の一覧に出る会話が、デスクトップアプリの左のセッション一覧と同じになる。

範囲外: 一覧の並びと見出しの分け方。

## 要件

### R1 別のアプリのフォルダに残った古い会話を出さない

- 要件: デスクトップアプリを2つ動かしているとき、今のアカウントでログインしていない方のアプリのフォルダに残った、今のアカウントの会話を、一覧に出さない。
- 決定者: Claude
- なぜ: 利用者が、一覧にデスクトップアプリの左の一覧より多い会話が出ると伝えた。画像の「週次調査」「記憶診断」などは、会社のアカウントでログインしているアプリのフォルダに残った、個人のアカウントの古い会話だった。
- 受け入れ条件 R1-1: 今のアカウントでログインしているアプリがあれば、一覧に足す止まった会話は、そのアプリのフォルダの会話だけ。
- 受け入れ条件 R1-2: `config.json` を読めないか、今のアカウントでログインしているアプリが無ければ、今までの選び方で出す。

### R2 アーカイブした会話を、動いていても出さない

- 要件: デスクトップアプリの保存ファイルにあるのに左の一覧に出ていない会話(アーカイブした会話・会話を消す前の id・別のアプリに残った会話)は、プロセスが動いていても一覧に出さない。ほかのアカウントの、アーカイブした会話も同じ。
- 決定者: Claude
- なぜ: R1 と同じ。0207 の PG と QA は、アーカイブした後も VS Code がプロセスを動かし続けたので、一覧に残っていた。
- 受け入れ条件 R2-1: アーカイブした会話が `claude agents --json` にあっても、一覧の行に出ない。
- 受け入れ条件 R2-2: 会話を消す前の id が `claude agents --json` にあっても、一覧の行に出ない。
- 受け入れ条件 R2-3: ほかのアカウントのアーカイブした会話が `claude agents --json` にあっても、一覧の行にも `tabs` にも出ない。

### R3 今できていることを減らさない

- 要件: VS Code やターミナルで始めた会話は今までどおり一覧に出し、アーカイブした会話のタブを前に出したときも、そのフォルダを見張れる。
- 決定者: Claude
- なぜ: VS Code の環境は、デスクトップアプリの機能と使い勝手を一切落とさない(ADR 0201-5)。
- 受け入れ条件 R3-1: 保存ファイルのどこにも無い会話は、一覧の行に出る。
- 受け入れ条件 R3-2: 今のアカウントのアーカイブした会話は、行に出なくても `tabs` にある。同じタブの名前の行が一覧にあれば、その行の `cwd` になる。

### 分けたタスク

### 決まっていない問い

## 設計

### ADR

- `docs/adr/0208-1-team-list-only-signed-in-sidebar.md`(R1・R2・R3-1)

### 置くファイルと名前・データ

どれも `claude/vscode-team-list/` の既にあるファイルを直す。新しいファイルは無い。仕様は `docs/specs/team_list.py.md` を直した(R1・R2・R3)。

`desktop_sessions.py`(全体を読む)

- `Record` に、`left: frozenset[str] = frozenset()` を足す。会話を消す前の id で、`priorCliSessionIds`(文字列の配列)の要素と `priorCliSessionLeftAt`(辞書)のキーと、保存ファイルの `cliSessionId` を合わせ、`Record.cli` を除いたもの(消した後にまだ話しかけていない会話は、`cli` が None なので、`cliSessionId` も入る)。どれかの形が違えば、それだけを除く。`record_of` が作る。(R2-2)
- `Store` に、`archived: frozenset[str] = frozenset()`(動いている会話の id のうち、アーカイブした会話の保存ファイルにあるもの)と、`signed_in: bool = False`(そのフォルダのアプリが、そのフォルダのアカウントと組織でログインしているか)を足す。(R1-1・R2-1)
- `Desktop` に、`hidden: frozenset[str] = frozenset()`(今のアカウントのフォルダの保存ファイルにあるが、`records` の `cli` でない id)を足す。`others` は、ほかのアカウントのフォルダの保存ファイルにある id の全部(`cli`・`left`・`archived`)から、`records` の `cli` を除いたものにする。(R2)
- `signed_in_account(root) -> tuple[str, str] | None` を足す。`<root>/config.json` の `lastKnownAccountUuid` と `lastActiveOrgUuid`。無い・読めない・JSON でない・どちらかが空でない文字列でないときは None。(R1-1・R1-2。ADR 0208-1 の番号はここに付ける)
- `ids_of(data) -> set[str]` を足す。保存ファイルの中身から、`cliSessionId` と `priorCliSessionIds` の要素と `priorCliSessionLeftAt` のキーのうち、空でない文字列を集める。`record_of` の `left` と `find_archived` の両方が使う。(R2-2)
- `find_archived(paths, wanted) -> frozenset[str]` を足す。アーカイブした会話の保存ファイル `paths` のどれかの `ids_of` にある、`wanted` の id を返す。アーカイブした会話は 2,000 件を超え、全部で 860 MB あり、全部を JSON として読むと5秒かかるので、ファイルをバイト列で読み、`wanted` の id のどれかを含むファイルだけを JSON として読む(この PC で 0.5 秒)。`wanted` が空なら何も読まず、全部見つかったら残りを読まない。読めないファイルは飛ばす。(R2-1・R2-2・R2-3)
- `read_folder` は、アーカイブしていない会話の Record と、アーカイブした会話(`archived-sessions.idx` にあるか `isArchived` が真)の保存ファイルのパスの両方を返す。
- `read_stores(roots, live_ids=frozenset())`: 全部のフォルダを `read_folder` で読んだ後、`live_ids` のうち、どのフォルダの Record の `cli` にも `left` にも無い id を `wanted` にし、フォルダごとに `find_archived` をかけて `Store.archived` にする。`read_desktop` は、`live_ids` を渡す。(R2-1・R2-2・R2-3)
- `select_stores`: 今のアカウントのフォルダ(`account` が None なら全部)のうち `signed_in` のものがあればそれだけに、無ければ全部に `choose` をかけて `records` にする。`account` が None なら `others` と `hidden` は空。`choose` は変えない。

`team_list.py` の `is_other_account`・`tab_folders`・`build_tree`

- `is_other_account` は変えない(`others` に入る id が増えることで R2-3 を満たす)。
- `build_tree`: ほかのアカウントの行を捨てた後、`sessionId` が `desktop.hidden` にある行を、ツリーに出す行から分ける。`tabs` は、分けた行を `prepare` して `tab_folders` にかけた辞書に、ツリーに出す行の辞書を上書きしたもの。`build_tree` の説明の文に `hidden` を足す。(R2-1・R2-2・R3-2)

### 手順

1. テストを先に書き、`desktop_sessions.py`、`team_list.py` の順に直す。
2. lint と、`tests/test_desktop_sessions.py`・`tests/test_team_list.py`・`tests/medium_test_desktop_sessions.py`・`tests/medium_test_team_list.py` を走らせる。
3. この PC で `python claude/vscode-team-list/team_list.py` を走らせ、会話の行の `sessionId` を集めて確かめる。(R1-1・R2-1・R3-1)
   - 名前が「週次調査」「記憶診断」で始まる行が無い。
   - 行の `sessionId` が、`%APPDATA%\Claude\claude-code-sessions\03e7cd44-5d97-4efb-a0d4-44f384648c09\678dcb75-1560-48a1-ab42-f7fcd4c272cd` のアーカイブしていない会話の全部と同じで、ほかにあるのは、保存ファイルのどこにも無い会話だけ。

### テスト一覧

残すテスト。今あるテストで消すものは無い。

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| select_stores: ログインしているアプリのフォルダがあれば、動いている会話がほかのフォルダにもあっても、そのフォルダだけを records にし、ほかを hidden にする | small | R1-1・R2 |
| select_stores: ログインしているアプリのフォルダが無ければ、動いている会話のあるフォルダを選ぶ | small | R1-2(今ある「今のアカウントのフォルダの中で_動いている会話のあるフォルダを選ぶ」で足りれば足さない) |
| select_stores: アーカイブした会話と、消す前の id が、今のアカウントなら hidden、ほかのアカウントなら others に入り、records の cli はどちらにも入らない | small | R2-1・R2-2・R2-3 |
| record_of: 消す前の id を left に集め、cli は入れない。消した後にまだ話しかけていない会話は、cliSessionId も left に入る | small | R2-2 |
| build_tree: hidden の行はツリーに出ず、tabs には出る。同じタブの名前の行がツリーにあれば、その cwd になる | small | R2-1・R3-2 |
| build_tree: 保存ファイルに無い行は出る | small | R3-1(今ある「ほかのアカウントのフォルダの会話は捨て_…」の「不明」の行で足りれば足さない) |
| read_stores: config.json のアカウントと組織が両方同じフォルダだけが signed_in。config.json が無い・壊れているなら全部 False | medium | R1-1・R1-2 |
| read_stores: 動いている会話の id が、idx か isArchived でアーカイブした会話の cliSessionId か消す前の id にあれば archived に入る。cliSessionId の無いアーカイブした会話の消す前の id も入り、ほかの文の中に出てくるだけの id は入らない | medium | R2-1・R2-2・R2-3 |

### サブタスクの前提

## 実装

- テスト: `tests/test_desktop_sessions.py`・`tests/test_team_list.py`・`tests/medium_test_desktop_sessions.py`・`tests/medium_test_team_list.py` の 105 件が成功。`python scripts/lint.py` は指摘なし。全部のテストは走らせていない(作業ブランチの CI で走る)。
- 足さなかったテスト: R1-2 の small と R3-1 は、設計が挙げた今あるテストで足りる。
- この PC での確かめ(2026-12-22。R1-1・R2-1・R3-1): 直す前は 69 件、直した後は 39 件。
  - 「週次調査」「記憶診断」で始まる行は無い。
  - 39 件は、設計の手順3のフォルダのアーカイブしていない会話 39 件と過不足なく同じ。保存ファイルに無い会話は、このとき1つも動いていなかったので、R3-1 はテストでだけ確かめた。
  - アーカイブした後も動いている「role-model-effort PG」「role-model-effort QA」は、行に無く、`tabs` にはある(R2-1・R3-2)。
- 時間: 保存ファイルを読む時間は、アーカイブした会話を探す分で 0.16 秒から 0.32 秒になった。`team_list.py` の全体は、直した後が 9.6〜16.7 秒、直す前が 16.8〜18.6 秒で、直す前から遅い。`extension.js` は 20 秒で打ち切る。遅い所はこのタスクでは調べていない。

## レビュー

### 設計レビュー

- [x] R2-2: 消した後にまだ話しかけていない会話で、`cliSessionId` が `priorCliSessionLeftAt` にも残っているとき、消す前の id が一覧に出る。`record_of` はこのとき `cli` を None にするのに、設計の `left` は保存ファイルの `cliSessionId` を除くので、その id は `records` の `cli` にも `left` にも入らず、`hidden` にも `others` にも入らない。仕様の「その会話の `cliSessionId` でないもの」も同じ。
- [x] R2-2・R2-3: 会話を消した後にアーカイブした会話の、消す前の id が、`hidden` にも `others` にも入らない。設計と仕様は、アーカイブした会話の `cliSessionId` だけを読むと決めているが、R2-2 はアーカイブした会話を除いていない。この PC には、`cliSessionId` が無く、消す前の id だけを持つアーカイブした会話が 29 件ある(2026-12-22 に読んだ。`priorCliSessionIds` は、どのファイルでも先頭の 4096 バイトより後ろにある)。
- [x] `docs/specs/team_list.py.md` の保存ファイルの行に「`archived-sessions.idx` にある会話と、`isArchived` が真の会話は読まない」が残り、足した「アーカイブした会話は、`cliSessionId` だけを読む」と食い違う。

### 実装レビュー

指摘なし
