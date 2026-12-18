# 0204-vscode-team-account VS Code のチーム表示と会話が、どの Claude のアカウントで動くかが分かる

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 利用者が設計に進めると言う)
- [x] 2. 一覧が今のアカウントの会話だけになり、見出しの横にアカウントが出る(依存: 1)(完了条件: 個人のアカウントの VS Code で、会社のアカウントの会話が出ず、個人のアカウントのメールアドレスが見出しの横に出る画像がある)
- [x] 3. アカウントを切り替えると一覧も切り替わる(依存: 2)(完了条件: 利用者が VS Code の Claude を別のアカウントにして、見出しと会話が切り替わるのを確かめる)

## ゴール

VS Code のチーム表示と、そこから開く会話が、どの Claude のアカウント(会社か個人か)で動くかが分かり、アカウントに応じた表示になる。

範囲外: デスクトップアプリ側の表示を変えること。

## 要件

### R1 一覧は、VS Code の Claude が今使っているアカウントの会話だけを出す

- 要件: VS Code のチームの一覧には、VS Code の Claude(拡張機能)が今ログインしているアカウントの会話だけを出し、ほかのアカウントの会話を出さない。VS Code の Claude でアカウントを切り替えたら、一覧もそのアカウントの会話に切り替わる。
- 決定者: 利用者
- なぜ: 会話とアカウントは不可分で、アカウント A を使っているのに B の会話が出るのは筋が通らない。
- 受け入れ条件 R1-1: VS Code の Claude が個人のアカウントのとき、会社のアカウントのデスクトップアプリの会話が一覧に出ない。
- 受け入れ条件 R1-2: VS Code の Claude を会社のアカウントに切り替えると、一覧に会社のアカウントの会話が出て、個人のアカウントの会話が出なくなる。

- 受け入れ条件 R1-3: アカウントの数を決め打ちせず、3つ目・4つ目のアカウントでも、そのアカウントでログインしたときに、そのアカウントの会話だけが出る。

### R2 一覧の上に、今のアカウントを出す

- 要件: チームの一覧の上に、VS Code の Claude が今ログインしているアカウントを出す。「会社」「個人」のような決め打ちの名前でなく、アカウントそのものが分かる名前で出し、アカウントが増えても、それぞれが区別できる。
- 決定者: 利用者
- なぜ: アカウントに応じた表示になっていないと、今どちらのアカウントで動いているかが分からない。アカウントが3つ、4つと増えても、それぞれ別に出せるのが当然。
- 受け入れ条件 R2-1: 一覧の上に、今ログインしているアカウントが出て、アカウントを切り替えると、その表示も切り替わる。
- 受け入れ条件 R2-2: 違うアカウントのとき、一覧の上の表示が違う。
- モックアップ: `0204-vscode-team-account/account-header.svg`

### 分けたタスク

### 決まっていない問い

## 設計

### ADR

- 0204-1(採用): チームの一覧は、VS Code の Claude が今ログインしているアカウントの会話だけを出し、そのアカウントを見出しに出す。今のアカウントのフォルダの中で出すフォルダを選ぶのは、0203-1 のとおり。
- 読んだ ADR: 0203-1(保存ファイルを読む作り・読めなければ一覧を止めない)、0201-5(デスクトップアプリの使い勝手を落とさない)、0201-3(並びと印)。
- 出典: 前提は、2026-12-18 にこの PC で `~/.claude.json`・`%APPDATA%\Claude` と `~/.claude-multi/accounts/Claude-sdtrans` の `claude-code-sessions/*/*/`・`~/.claude/projects/*/*.jsonl` を読んで確かめた(ADR 0204-1 の前提)。

### 置くファイルと名前・データ

すべて `claude/vscode-team-list/` の下。仕様は `docs/specs/team_list.py.md`(設計のコミットで直した。PG は、直した仕様の「アカウント」の行に合わせる)。

- `account.py`(新しく作る)(R1・R2)。冒頭の説明に、仕様のパスと ADR 0204-1 を書く。
  - `Account`(`NamedTuple`): `uuid`・`org`・`email`・`org_name`・`plan`(どれも str。`org_name` と `plan` は無ければ空)。
  - `read_account(config_dir: str | None = None) -> Account | None`: `config_dir`(省くと、環境変数 `CLAUDE_CONFIG_DIR` があればその値、無ければ `~`)の下の `.claude.json` の `oauthAccount` の `accountUuid`・`organizationUuid`・`emailAddress`・`organizationName`・`planDisplayName` を読む。ファイルが無い・JSON でない・`accountUuid`・`organizationUuid`・`emailAddress` のどれかが空か文字列でなければ None。
  - `read_owner(session_id: str, projects: Path) -> tuple[str, str] | None`: `<projects>/*/<session_id>.jsonl` の、`type` が `session-owner` の最後の行の `(accountUuid, organizationUuid)`。ファイルが無い・その行が無い・読めなければ None。ファイルは行ごとに読み、`session-owner` を含まない行は JSON として読まない(記録は数 MB になるため)。
  - `label(account: Account | None) -> str`: `<email> · <org_name>(<plan>)`(全角の括弧)。`org_name` が空か `<email>'s Organization`(個人の組織の既定の名前)なら ` · <org_name>` を省き、`plan` が空なら `(<plan>)` を省く。None なら「アカウントを読めません」。(R2-2: 同じメールアドレスで組織が違っても表示が違う)
- `desktop_sessions.py`(R1)
  - `read_stores` は、フォルダごとに、`claude-code-sessions/<a>/<o>/` の `(a, o)` も返す。
  - `read_desktop(live_ids, account: Account | None, roots=desktop_roots)` は、`Desktop`(`NamedTuple`: `records`・`others`)を返す。`account` が None なら、`records` は今の `choose` の結果、`others` は空。`account` があれば、`records` は、`(a, o)` が `(account.uuid, account.org)` のフォルダだけに今の `choose` をかけた結果、`others` は、ほかのフォルダの Record の `cli`(None を除く)の集合。どこで例外が出ても `Desktop([], set())`(今と同じく一覧は止めない)。
- `team_list.py`(R1・R2)
  - `build_tree(raws, folder, read_ticket, read_updated=no_updated, desktop=Desktop([], set()), owner=no_owner, account=None)`: `claude agents --json` の行のうち、次で「ほかのアカウント」と決まった行を捨ててから、今までどおりに作る。`account` が None なら捨てない。
    1. `sessionId` が `desktop.records` のどれかの `cli` なら、今のアカウント。
    2. 1でなく、`desktop.others` にあれば、ほかのアカウント。
    3. 1・2でなく、`owner(sessionId)` が None でなく、`(account.uuid, account.org)` と違えば、ほかのアカウント。
    4. ほかは、今のアカウント(分からない会話は出す)。
  - 出力に `"account": label(account)` を足す。`error` のときは出さない。
  - `main` は、`read_account()` を1回読み、`desktop(session_ids(raws), account)` と、`owner` に `read_owner`(`projects` は `read_updated` と同じ所)を渡す。
- `extension.js`(R2): チームのツリービュー(`createTreeView("agentConfigTeamList", ...)` の `view`)の `description` を、`refresh` で読んだ出力の `account` にする。出力が `error` か読めなければ、空にする。`refresh`(181〜200行目)と `activate` の 691 行目あたりだけを変える。
- `install_team_list.py`: `SOURCES`(19行目)に `account.py` を足す。

### 手順

1. 上のとおり実装し、テスト一覧のテストを通す。(R1・R2)
2. `python claude/vscode-team-list/install_team_list.py` で入れ、VS Code を読み直す。VS Code の Claude が個人のアカウントのとき、一覧の見出しの横に個人のアカウントのメールアドレスが出て、会社のアカウントのデスクトップアプリの会話(例: agent-config PL)が出ないことを、画面の画像で確かめる。(R1-1・R2-1)
3. R1-2・R2-2(会社のアカウントに切り替えた後)は、VS Code の Claude のログインを切り替えるのが利用者の操作なので、PG が利用者に、VS Code の Claude で `/login` して会社のアカウントにしてもらい、一覧の見出しと会話が切り替わるのを確かめてもらう。確かめた後、元のアカウントに戻すかは利用者が決める。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| medium_test_account: `.claude.json` の `oauthAccount` からアカウントを読む・欠けていれば None・`CLAUDE_CONFIG_DIR` の下を読む | medium | R1-1・R2-1 |
| medium_test_account: 会話の記録の最後の `session-owner` の行のアカウントを返す・無ければ None | medium | R1-1 |
| test_account: `label` がメールアドレスと組織とプランを出し、個人の組織の既定の名前と空の組織・プランは省き、None なら「アカウントを読めません」。同じメールアドレスで組織が違えば違う表示になる | small | R2-1・R2-2 |
| test_desktop_sessions: アカウントのフォルダだけを `records` にし、ほかのアカウントのフォルダの会話を `others` にする(アカウントが3つ以上でも) | small | R1-1・R1-2・R1-3 |
| test_desktop_sessions: アカウントが None なら今までどおり | small | R1 |
| test_team_list: 1〜4の順で、ほかのアカウントの行を捨てる(デスクトップアプリの会話を VS Code で開いて記録に今のアカウントの `session-owner` が入っても、保存ファイルのアカウントで決まる) | small | R1-1・R1-2・R1-3 |
| test_team_list: 出力の `account` が `label` の値で、`error` のときは無い | small | R2-1 |
| medium_test_install_team_list: 入れたフォルダに `account.py` がある | medium | R1 |

### サブタスクの前提

## 実装

コミット 02e2e3b。設計のとおりに、`account.py` を足し、`desktop_sessions.py`・`team_list.py`・`extension.js`・`install_team_list.py` を直した。

- 設計との違い: 設計が決めていなかった内部の名前を足した。`desktop_sessions.Store`(フォルダのアカウント・組織・Record)・`select_stores`(今のアカウントのフォルダを選ぶ、ファイルに触らない関数)・`NO_DESKTOP`(lint の B008 のため)・`team_list.projects_dir`(`read_updated` と `read_owner` が同じフォルダを使うため)。`SESSION_ID` は `account.py` に移し、`team_list.py` はそれを使う。`extension.js` は、`TeamTree.account` を `refresh` で決め、`onDidChangeTreeData` で見出しの `description` に入れる。
- 実行したテスト: `python -m unittest discover -s tests -p "*test_*.py"`(small と medium、327 件)が成功。`python scripts/lint.py` が成功。
- この PC(個人のアカウント)で `python claude/vscode-team-list/team_list.py` を動かした出力の `account` は `icanflyandfall@gmail.com(Ultra)` で、会社のアカウントの会話(agent-config PL など)は出ない。
- 手順 2: 利用者の許可を得て `install_team_list.py` で入れた。利用者が読み直して、個人のアカウントの見出しが出ると言った(画像は無い)。
- 手順 3: 利用者が VS Code の Claude で `/login` して会社のアカウントにし、見出しの横が会社のアカウント(`<メールアドレス> · <組織>`)に変わり、会社のアカウントの会話(agent-config PL・LogiFee PL など)が出るのを、画面で確かめた(R1-2・R2-2)。画面の画像は、メールアドレスが写るので、リポジトリに置かない。個人のアカウントに戻すかは、利用者が決める。
- レビューの指摘の直し: `label` の括弧を全角にした(`account.py`・`tests/test_account.py`)。仕様 `docs/specs/team_list.py.md` の出力の行は `(<planDisplayName>)` が半角で、設計と合意したモックアップの全角と食い違う(SE が直す)。Nit(画像)は、個人のアカウントの画面は利用者が確かめたが、メールアドレスが写るので画像をリポジトリに置かず、直さない。手順 3 は利用者の操作。

## レビュー

- [x] 設計の `label` は `<email>(<plan>)` だけだが、アカウントは `(accountUuid, organizationUuid)` の組で、同じアカウントが同じプランの2つの組織に入っていると、どちらでも表示が同じになり、R2-2(違うアカウントのとき表示が違う)に合わない(この PC でも、同じ accountUuid が2つの組織のフォルダを持つ。`oauthAccount` には `organizationName` もある。2026-12-18 に読んだ)。
- [x] ADR 0204-1 の「置き換える: 0203-1 の…(理由3)」は、設計・仕様と食い違う。設計と仕様は、今のアカウントのフォルダの中で、0203-1 の理由3の選び方(動いている会話のあるフォルダ、無ければ最近のフォルダ)をそのまま使い、仕様の行も (ADR 0203-1・0204-1) を指す。後のタスクが理由3を効いていない決定と読む。
- [x] `account.py` の `label` は半角の括弧 `(` `)` でプランを囲むが、設計の `label` の行は全角の括弧で、合意したモックアップ `account-header.svg` も全角の括弧(U+FF08・U+FF09)。`tests/test_account.py` の期待値も半角。
- [x] Nit: サブタスク2の完了条件は「…見出しの横に出る画像がある」だが、実装の節には「画像は無い」とある(手順3は利用者が画面で確かめた)。
