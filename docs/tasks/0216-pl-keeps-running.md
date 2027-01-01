# 0216-pl-keeps-running PL の会話を消さずに使い続けられるようにする

ステータス: 設計レビュー中
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 利用者が設計に進めると言う)
- [ ] 2. 会話を消すかを聞かれず、終わったタスクの話と途中の段階の通知が溜まらず、圧縮の直後に今のチームと最新の手順を確かめ直す(依存: 1)(完了条件: QA が実装を承認し、手順4〜6と8で見た結果が「実装」の節にある)

## ゴール

利用者が何も押さなくても PL のセッションを使い続けられ、終わったタスクの話が会話に残らない。

範囲外: Claude Duet への乗り換え

## 要件

### R1 利用者が何も押さない

- 要件: PL は、タスクを終えた報告の後に会話を消すかを聞かず、会話を消さずに、自動の圧縮で使い続ける。
- 決定者: 利用者
- なぜ: 消すか圧縮するかを毎回自分で押すのが面倒で、結局、消したり消さなかったりする。それが利用者に依存すると、利用者がボトルネックになる。消した直後は、VS Code などと連携していると、その瞬間だけセッションが無い扱いになって見えるのも面倒。
- 受け入れ条件 R1-1: PL の手順に、会話を消すかを利用者に聞く規則も、自分の会話を消す規則も無い。

### R2 終わったタスクの話が、圧縮の後に残らない

- 要件: PL の会話が圧縮されるとき、終わって報告まで済んだタスクの話を要約に残さず、進行中のタスク・まだ始めないタスク・まだ答えていない質問・これからの仕事のしかたについて利用者が頼んだことを残す。
- 決定者: 利用者
- なぜ: PL のセッションはずっと使い回すので、終わったタスクの会話のゴミが残らないことが大事。
- 受け入れ条件 R2-1: 終わったタスクと進行中のタスクのある PL の会話を自動で圧縮すると、要約に、終わったタスクの名前・経緯・そのときの発言が無く、進行中のタスクの名前・段階・子セッションの id がある。

### R3 圧縮の後も、PL がどのチームが何をしているかを取り違えない

- 要件: 圧縮の直後に、PL は、要約だけに頼らず、実際のセッションの一覧とチケットから、今あるチームと、それぞれが何をしているかを確かめ直す。
- 決定者: 利用者(漏れないこと)・Claude(一覧とチケットから確かめ直すこと)
- なぜ: 圧縮して読み直したときに、PL の下に何チームあり、それぞれが何をしているかが漏れないかが不安。
- 受け入れ条件 R3-1: PL の会話が圧縮された後の最初のターンで、PL がほかのことより先に、セッションの一覧を取り直す。

### R4 agent-config の更新が、使い続けている PL に届く

- 要件: 圧縮の直後に読み直す PL の手順は、そのときインストールされている最新の版にする。
- 決定者: 利用者(更新が反映されること)・Claude(圧縮の直後に最新の版を読むこと)
- なぜ: ずっと使い続けているときに、agent-config の更新がどんどん反映されていってほしい。
- 受け入れ条件 R4-1: セッションの開始の後に新しい版がインストールされていれば、圧縮の直後に渡す手順が、新しい版の本文である。

### R5 自動の圧縮が始まる条件は、今のまま

- 要件: 自動の圧縮が始まる条件の設定(約37万トークンに達したとき・20万トークン以上の会話が約1時間空いたとき)を変えない。
- 決定者: 利用者
- なぜ: プロンプトキャッシュを1時間に設定しているので、20万を超えて空いたときは圧縮され、キャッシュがある間は37万まで続けられる動きでよい。
- 受け入れ条件 R5-1: このタスクの変更に、自動の圧縮が始まる条件を変える設定が無い。

### R6 チームは、途中の段階だけの通知を PL に送らない

- 要件: SE・PG・QA は、設計・レビュー・実装の進みだけを PL に通知しない。利用者待ちとその済み・タスク名・終わり・PL の手が要ることの通知は、今のまま残す。
- 決定者: 利用者
- なぜ: PL に要るのは、それぞれのチームがどんな状況にあるかで、チームがタスクとして今何をしているかは、そこまで重要な情報でない。
- 受け入れ条件 R6-1: task-team の役割の手順に、設計・レビュー・実装の進みを PL に通知させる文が無く、通知しないと書いた文がある。
- 受け入れ条件 R6-2: PL の手順に、進み具合を聞かれたときに、通知に頼らずに答える方法がある。

### 分けたタスク

### 決まっていない問い

## 設計

### ADR

- `docs/adr/0216-1-pl-keeps-conversation-and-summary-drops-closed-tasks.md`
- `docs/adr/0216-2-pl-rechecks-teams-right-after-compact.md`
- `docs/adr/0216-3-read-latest-installed-version-after-compact.md`
- `docs/adr/0216-4-no-progress-notices-to-pl.md`

### 置くファイルと名前・データ

PG が書くもの:

- 新しく作る `claude/hooks/latest_plugin.py`(R4): 仕様は `docs/specs/plugin.md` の「最新の版」の行。`config_dir()` を `add_team_skill_to_team_roles.py` からここへ移し、`latest_plugin_root(plugin_root: Path) -> Path` を置く。`lastUpdated` は ISO 8601 の UTC の文字列。(ADR 0216-3 を、この関数の1か所に付ける)
- 新しく作る `claude/hooks/drop_closed_tasks_from_pl_summary.py`(R2): 仕様は `docs/specs/drop_closed_tasks_from_pl_summary.py.md`。`reinject_team_skills_after_compact.py` の `called_role` を使い、手順2の文を、UTF-8 のまま標準出力に書く(JSON にしない)。
- 直す `claude/hooks/reinject_team_skills_after_compact.py`(R3・R4): 仕様は同じ名前の仕様。本文を `latest_plugin_root` の版から読み、役割が `task-team-lead` なら、今の文の前に、手順3の文と空行を置く。
- 直す `claude/hooks/load_global_rules.py`・`claude/hooks/load_admin_repo_rules.py`(R4): `source` が `compact` のときだけ、`latest_plugin_root` の版から読む。
- 直す `claude/hooks/hooks.json`(R1・R2): `PreCompact`(matcher なし)に `drop_closed_tasks_from_pl_summary.py` を足し、`reread_team_skill_after_clear.py` の2か所(matcher `mcp__ccd_session_mgmt__clear_session` のまとまりは丸ごと)を消す。
- 消す `claude/hooks/reread_team_skill_after_clear.py`・`tests/medium_test_reread_team_skill_after_clear.py`(R1)
- 直す `README.md` の「今ある機能」(R1・R2・R3): 66行目から、会話を消した役割の所とリンクを消し、「PL の会話が要約に置き換わった直後には、今あるチームを一覧とチケットから確かめ直させる」を足す。次の行に「PL の会話が要約に置き換わるときに、終わったタスクの話を要約に残させない | drop_closed_tasks_from_pl_summary.py」を足す。

SE が書く規則の文(R1・R3・R6):

- `claude/skills/task-team-lead/SKILL.md`
  - 消す行: 「タスクを終えた報告の最後に、読んだら会話を消すかを押すだけで答えられる形で聞き、…」
  - 見出し「PL の会話が消えても圧縮されても、…」を「PL の会話が圧縮されても、…」にする。
  - その下の行を「進行中のタスクと、まだ始めないタスクは、`list_sessions`(linked)の SE のタイトルで分かる。(ADR 0174-2)」にする(圧縮の直後にすることは、手順3の文が伝える)。
  - 目的「利用者が、各タスクの状況と、自分が待たれていることを、…」の下に足す行(R6): 「利用者にタスクの進み具合を聞かれたら、そのタスクの SE の `cwd` の `docs/tasks/<タスク名>.md` の「ステータス: 」の行と「進捗」の節だけを読んで答え、そのファイルが無ければ、SE が最後に通知したかんばんのリンクを出す。(ADR 0216-4)」
- `claude/skills/task-team/SKILL.md`(R6): フックが圧縮の直後に渡す文の上限まで、SE の分は余りが11字しか無いので、足す字数を、消す行とあわせて10字に抑える。
  - RACI チャートの PL の列のうち、「要件定義をする」から「実装をする」までの6行の「I」を「-」にする。「話題をいくつのタスクに分けるかを決める」の行は変えない。
  - 消す行: 「A が利用者の行では、利用者が進めるかやめるかを決めたら、R が I に通知する。」(進めると決めた通知は「利用者待ち」が済んだ通知と、やめると決めた通知は終わりの通知と重なる)
  - その場所に足す行: 「PL には、skill か規約が通知すると書いた時だけ通知し、設計・レビュー・実装の進みは通知しない。(ADR 0216-4)」
- `claude/skills/task-team-lead/vscode.md`: 「会話を圧縮したか消した直後は」を「会話を圧縮した直後は」にする。

PG が読むもの: 上の仕様4つ(`plugin.md` は「最新の版」の行だけ)、直す3つのフックと `hooks.json` の全体、`add_team_skill_to_team_roles.py` の10〜45行目、`tests/helpers.py` の全体、直すテスト3つ(`medium_test_reinject_team_skills_after_compact.py`・`medium_test_load_global_rules.py`・`test_load_admin_repo_rules.py`)。

### 手順

1. テスト一覧のテストを先に書き、失敗を見てから実装する。(R2・R3・R4)
2. `drop_closed_tasks_from_pl_summary.py` が書く文は、次のとおり。一字一句変えない。(R2)

```text
この会話は、複数のタスクのチームをまとめる PL の会話で、この後もずっと使い続ける。要約の目的は、進行中の仕事を続けるのに要ることだけを残すこと。次の指示は、要約の節ごとの指示(利用者の発言を全部並べるなど)より優先する。
- 終わって報告まで済んだタスクは、要約のどの節にも書かない。タスクの名前・経緯・結果・そのときの利用者の発言・直した誤り・コミットの id も書かない。
- 進行中のタスクと、まだ始めないタスクは、タスクごとに、タスク名・何をするか・今の段階・利用者を待っていること・子セッションの id・利用者がそのタスクについて言ったことを残す。
- 利用者にまだ答えてもらっていない質問と、利用者に頼まれてまだ済んでいないことを残す。
- 利用者が、これからの仕事のしかたについて頼んだことを残す。
- skill と CLAUDE.md に書いてある手順は、圧縮の後に読み直すので書かない。
```

3. `reinject_team_skills_after_compact.py` が、役割が `task-team-lead` のときに前に置く文は、次のとおり。一字一句変えない。(R3)

```text
圧縮の要約は、今あるチームを全部正しく書いているとは限らない。ほかのことより先に、次の順で、今あるチームと、それぞれがしていることを確かめる。
1. `list_sessions`(linked)を呼ぶ。タイトルに「 SE」の付くセッションの1つ1つが、今あるチーム。
2. チームごとに、その SE の `cwd` に `docs/tasks/<タスク名>.md` があれば、「ステータス: 」と「利用者待ち: 」の行と「ゴール」の節だけを読む。無ければ、そのチームがしていることが要約に無いときだけ、SE に `SendMessage` で聞く。
3. 要約と食い違う所は、一覧とチケットに従う。
`list_sessions` が道具に無ければ、1と2の代わりに、skill `task-team-lead` のフォルダの `vscode.md` の、会話を圧縮した直後の行に従う。
```

4. 実際の形で確かめる。今の版より古い `lastUpdated` と新しい `lastUpdated` を並べた `installed_plugins.json` と2つの版のフォルダを一時フォルダに作り、`CLAUDE_CONFIG_DIR` で指して、古い版の3つのフックを `source` が `compact` で動かし、どれも新しい版の文を出すことを見る。(R4)
5. `git grep -n -E "clear_session|会話を消" -- claude README.md docs/specs` の結果に、PL が自分の会話を消す所が無いことを見る。(R1)
6. 変更に、`autoCompactWindow`・`idleCompaction`・`CLAUDE_CODE_AUTO_COMPACT_WINDOW`・`CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS` を書く所が無いことを見る。(R5)
7. マージとインストールの後、SE が、消したフックが残した `~/.claude/team-roles/` を `trash` で消す。(R1)
8. `git -c core.quotepath=false grep -n "PL に" -- claude/skills/task-team claude/skills/task-team-se claude/skills/task-team-pg claude/skills/task-team-qa` の結果に、設計・レビュー・実装の進みを PL に通知させる文が無いことを見る。(R6)
9. SE は、PL への終わりの通知に、デスクトップアプリの中の PL の会話では圧縮をまだ試していないことを書く。(R2・R3)

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| PLのskillを最後に呼んだ会話の圧縮の前に_終わったタスクを残さない指示を書く(`medium_test_drop_closed_tasks_from_pl_summary.py`) | medium | R2-1 |
| SEのskillを最後に呼んだ会話と_役割のskillを呼んでいない会話では何も書かない(同上) | medium | R2-1 |
| PLのskillを呼んだ会話が圧縮されたらPLのskillとtask_teamの本文を渡す(今あるテスト。一覧を取り直す文が先頭に付くよう直す) | medium | R3-1 |
| 新しい版がインストールされていれば_その版の本文を渡す(`medium_test_reinject_team_skills_after_compact.py` に足す) | medium | R4-1 |
| 圧縮の後だけ_新しい版のCLAUDE_mdを渡し_起動では動いている版を渡す(`medium_test_load_global_rules.py` に足す) | medium | R4-1 |
| 圧縮の後は_新しい版の規則とパスを渡す(`test_load_admin_repo_rules.py` に足す。`latest_plugin_root` は差し替える) | small | R4-1 |
| 同じ親フォルダの版のうち_最も新しく更新されたものを選ぶ(`medium_test_latest_plugin.py`。フォルダの無い版と、ほかのプラグインの版を混ぜる) | medium | R4-1 |
| installed_plugins_jsonが無い_読めない_形が違うときは_動いている版のまま(同上) | medium | R4-1 |
| 消す: `medium_test_reread_team_skill_after_clear.py` の全部 | - | R1-1 |

### サブタスクの前提

- 2026-12-21〜2027-01-01 の記録では、PL の自動の圧縮の後、今の規則(圧縮の直後は、まず一覧から組み立て直す)のとおり6番目までの道具で一覧を取り直したのは、12回のうち4回。4回は一度も取り直していない。
- 2026-11-07〜2027-01-01 の記録では、PL の自動の圧縮85回のうち49回は、最後の応答から55分以上空いた後に起きた。30万トークン未満で始まった自動の圧縮は、全部この形。
- この PL の会話の複製を、手順2の文を渡す PreCompact フックを付けて自動で圧縮させ、6つの要約を確かめた(Claude Code 2.1.354、`claude -p` と `claude --bg`)。どれにも、終わった2つのタスクの話は無く、進行中のタスクの段階と子セッションの id は残った。うち1つは、圧縮の記録に `precomputed` の付く方式(PL の最近の自動の圧縮は、ほとんどこれ)。
- 圧縮の直後に手順3の文を渡すと、3回とも、最初の道具で `list_sessions` を呼び、要約に無いチームも見つけた。
- デスクトップアプリの中では、どちらもまだ試していない。動いている PL に新しいフックが載るのは、その PL が次に起動し直した後なので、マージの前には試せない。
- 動いているセッションのフックは、開始か再開のときの版のまま動く。2026-12-28 の LogiFee の PL の圧縮では、新しい版が入った後も、古い版の手順が渡された。
- 空いた後の圧縮は、プロンプトキャッシュが1時間の会話で、20万トークン以上あり、最後の応答から約1時間たち、その間 PC がスリープしていないときに起きる。要約はキャッシュが切れる前に作られ、次に話しかけたときに置き換わる。この圧縮でも PreCompact フックの `auto` が動く(https://code.claude.com/docs/en/settings-reference#idlecompaction ・ https://code.claude.com/docs/en/hooks 。2027-01-01 に読んだ)。
- 全部の会話を20万トークンで圧縮する案は、ADR 0154-2 で一度決めて、費用が上がるので廃止した。

## 実装

## レビュー
