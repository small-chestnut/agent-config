# 0207-role-model-effort 役割ごとのモデルと effort を見直す

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 役割ごとのモデルと effort を利用者が決め、設計に進めると言う)
- [/] 2. チームが新しいモデルと effort で始まる(依存: 1)(完了条件: skill `task-team-lead`・`task-team-se`・`task-team` の文が R1・R2 のとおりで、QA が承認し、既定のブランチに入って、この PC にインストールされている)
- [ ] 3. VS Code で開いた PG の会話が low で動く(依存: 2)(完了条件: 利用者が VS Code でチームの会話を開き、記録の effort が PG は low、ほかの役割は high になっている)

## ゴール

task-team の役割ごとのモデルと effort を、Opus の high と Sonnet の high の分け方から、Opus の high と Opus の low の分け方に替えて役割で固定し、調べるサブエージェントは Sonnet の medium にする。

範囲外: Fable を役割に割り当てること。task-team の外の会話のサブエージェント。

## 要件

### R1 役割のモデルと effort を、Opus の high と Opus の low で固定する

- 要件: PL・SE・QA は Opus の high、PG は Opus の low にし、途中で替えない。
- 決定者: 利用者
- なぜ: タスクをよく知らないまま難しさの高低を見積もるのは難しく、要件定義の間にタスクが膨らむことは日常的にあり、途中でモデルを替えると替えること自体に費用がかかる。だから、最初からコスパのよいモデルを役割に割り当てて替えないのがシンプルでよい。Opus 5.6 は low でも総合スコアが 59 で、数字を単純に信用はしないが、版が上がってモデルが改善されたことは明らか。
- 受け入れ条件 R1-1: skill `task-team-lead` に、SE と QA を最新の Opus の high、PG を最新の Opus の low で開始し、利用者が頼まない限り替えないと書いてあり、QA を途中で替える手順がどの skill にも無い。
- 受け入れ条件 R1-2: VS Code の中で開始するコマンドの effort が、役割に決めた effort になる。

### R2 探す・読む・調べるサブエージェントを、Sonnet の medium にする

- 要件: task-team の役割が呼ぶ、探す・読む・調べるだけのサブエージェントは Sonnet の medium にする。レビューをするサブエージェントは Opus の high のままにする。Claude Code が Haiku に決めているものは変えない。
- 決定者: Claude(利用者が、サブエージェントなら Sonnet の medium という案を出し、この範囲に同意した)
- なぜ: 何も指定しないと、サブエージェントは呼んだ側と同じ Opus の high で動く。レビューの見逃しは既定のブランチに入る。
- 受け入れ条件 R2-1: skill `task-team` に、上の3つの分け方が書いてある。

### R3 VS Code で開いたチームの会話も、役割に決めた effort で動く

- 要件: VS Code で PG の会話を開いても low で、PL・SE・QA の会話を開いても high で動く。
- 決定者: 利用者
- なぜ: 5.6 で Opus が改善され、low を使う価値がだいぶ出てきた。
- 受け入れ条件 R3-1: `CLAUDE_CODE_ENTRYPOINT` が `claude-vscode` の会話で、最後に読んだ役割の skill(Claude が Skill ツールで読んだものも、利用者が `/agent-config:task-team-pg` のように打って読ませたものも)が `task-team-pg` なら low、`task-team-lead`・`task-team-se`・`task-team-qa` なら high が、会話の記録の assistant の行の `effort` に出る。会話が圧縮された後も同じ。役割の skill を読ませたターンの最初の応答は、まだ役割が決まっていないので除く。
- 受け入れ条件 R3-2: 役割の skill を読んでいない会話・サブエージェント・VS Code でない会話の effort は変わらない。
- 受け入れ条件 R3-3: VS Code の画面で effort を選び直しても、チームの会話は役割の effort で動く。

### R4 VS Code の画面の effort は、チームの会話では効かない

- 要件: VS Code で開いたチームの会話は、画面に出る effort と、利用者が画面で選んだ effort に関係なく、いつも役割の effort で動く。
- 決定者: 利用者
- なぜ: モデルを見直すこと自体をあまりやりたくなく、そのための最適化だから。VS Code の画面の effort は無視すればよいと覚える方が楽。
- 例外: 役割の skill を読ませたターンの最初の応答1回だけは、画面の effort で動いてよい(Claude の案に、利用者が 2026-12-22 に同意した)。
- 受け入れ条件: R3-3

## 設計

### ADR

- `docs/adr/0207-1-fixed-model-and-effort-by-role.md`(R1)
- `docs/adr/0207-2-lookup-subagents-on-sonnet-medium.md`(R2)
- `docs/adr/0207-3-vscode-role-effort-by-mod.md`(R3)
- 0170-2 の状態を「置き換え済み(0207-1)」、0205-4 の状態を「置き換え済み(0207-3)」にした。0174-5 は、置き換えたのが一部なので「採用」のまま。

### 置くファイルと名前・データ

規則の文(SE が書く):

- `claude/skills/task-team-lead/SKILL.md`(R1)
  - 目的「チームの数・モデル・追加の使用料で…」の見出しの ADR 番号 0170-2 を 0207-1 にする。
  - 「SE と QA は最新の Opus の high、PG は最新の Sonnet の high で開始し…」の行を、次にする: 「SE と QA は最新の Opus の high、PG は最新の Opus の low で開始し、利用者が頼まない限り、途中で替えない。(ADR 0206-1・0207-1)」
- `claude/skills/task-team-lead/vscode.md`(R1)
  - 開始のコマンドの `--effort high` を `--effort <SKILL.md でその役割に決めた effort>` にし、行の末尾の ADR の番号に 0207-1 を足す。
  - 最初のターンに確かめる行から、`modelSettings` の `effortLevel` を確かめて伝える所と「(ADR 0205-4)」を除き、権限モードを確かめる所だけを残す(R3。ADR 0207-3 の理由2)。行の末尾は「(ADR 0205-1)」になる。
- `claude/skills/task-team-se/SKILL.md`(R1)
  - 「1人で実装しないタスクは、設計を書き終えたら、設計レビューをするかを PL に通知し…」の行から、PL への通知を除く。通知は、PL が QA のモデルを替えるためだけのものだった(ADR 0174-5)ので、行の末尾の ADR の番号から 0174-5 を除き、「(ADR 0170-1)」にする。
- `claude/skills/task-team/SKILL.md`(R2)
  - 原則1 の終わりに、目的「サブエージェントの使用量で、利用者のお金が膨らまず、成果物の質も落ちない」を足し、その下に規則を置く: 「探す・読む・調べるだけのサブエージェントは、Agent の引数の `model` を `sonnet`、`effort` を `medium` にして呼び、レビューをするサブエージェントと、`web-fetch`・`claude-code-guide` は、`model` も `effort` も指定せずに呼ぶ。(ADR 0207-2)」

コード(PG が書く。R3):

- `claude/hooks/keep_role_effort_in_vscode.ts`: mod の hooks module。`register` で `turn.step` に1つだけフックを置く。
  - 役割の表: `task-team-lead`・`task-team-se`・`task-team-qa` は `high`、`task-team-pg` は `low`。表の上のコメントに、skill `task-team-lead` の開始の行と同じ値にすることと「ADR 0207-1・0207-3」を書く。
  - `e.agentId` があるか、`$.env.get('CLAUDE_CODE_ENTRYPOINT')` が `claude-vscode` でなければ、そのまま `next(e)`。
  - 役割は、会話の記録のファイル(`(await $.session.info()).transcriptPath`)から読む。`$.session.messages()` は、圧縮の前のやり取りを返さないので使わない。記録は消えずに後ろに足されるので、圧縮の後も前の行が残る。
    - 役割とする行は2つ: `type` が `assistant` で、`message.content` に `name` が `Skill` の `tool_use` があり、`input.skill` の `:` の後ろの名前が表にある行と、`type` が `user` で、文字列の `message.content` に `<command-name>/<プラグインの名前と : は有っても無くてもよい><表にある名前></command-name>` がある行。最後のものを役割とする。無ければそのまま `next(e)`。
    - `$.fs.read` は、4 MiB を超える答えを拒む(15 MB の記録で確かめた)。読み終えたバイトの位置を変数に覚え、応答ごとに、そこからファイルの終わりまでを、`offset` と `length`(4 MiB まで)で分けて読む。読んだうち最後の改行までを扱い、位置をそこまで進める。4 MiB の中に改行が無い行は飛ばす。`task-team-` を含まない行は JSON として読まない。
    - 記録のパスも一緒に覚え、応答のときに、パスが覚えたものと違うか、ファイルが覚えた位置より短ければ、位置を 0、役割を無しに戻して、先頭から読み直す(`/clear` で記録のファイルが替わっても、前の役割を引き継がないため。R3-2)。
  - 役割があれば `next({ ...e, effort: <表の値> })`。`turn.step` は流れてくる応答を返すので、`async function*` と `yield*` で書く。
- `docs/specs/plugin.md`: `hooks.json` が mod も登録することを足した(SE が書いた)。
- `claude/hooks/hooks.json`: `hooks` と並べて `"modules": ["./keep_role_effort_in_vscode.ts"]` を足す。
- `docs/specs/keep_role_effort_in_vscode.ts.md`: 仕様(SE が書く。R3-1〜R3-3)。
- `README.md`: 機能の一覧の「チーム」の表に、VS Code で開いたチームの会話を役割の effort で動かす行を1つ足す(SE が書く)。
- PG が読む所: 上の mod の型は、skill `plugin-authoring` が示す `types/claude-code.d.ts` の `TurnStepInput`(22162 行から 22203 行)だけ。

### 手順

1. 上の文を書き、足す・直す規則の行を `ask_rule_line_meaning_in_fresh_sessions.py` で3つの新しいセッションに読ませ、答えた意味が書いた意図と合うまで直す(R1-1・R1-2・R2-1)。
2. `git grep -n -E "Sonnet|sonnet|設計レビューをするかを" -- claude` で、役割に Sonnet を割り当てる文と、QA を替える手順が残っていないことを確かめる(R1-1)。
3. 引数 `model: sonnet`・`effort: medium` でサブエージェントを1つ呼び、エラーなく動くことを確かめる(R2-1)。
4. PG は `python scripts/build_plugin.py <出力先>` の後に `claude plugin validate <出力先>/plugin` を通し、`claude -p --plugin-dir <出力先>/plugin` で役割の skill を読ませた会話を、`CLAUDE_CODE_ENTRYPOINT=claude-vscode` を付けて `--resume` で開き直し、記録の `effort` を見る。PG と QA の2役割(1つは利用者が打つ形で読ませる)・`/compact` した PG の会話・記録が 4 MiB を超える PG の会話・skill を読んでいない会話・環境変数の無い再開の6通り(R3-1・R3-2)。R3-3 は、PG の会話を `--effort high` を付けて `--resume` で開き直し、記録の `effort` が low のままかを見る(試すテストは残さない。GitHub Actions に `claude` が無く、毎回は走らせられない)。
5. マージとインストールの後に、利用者に VS Code で PG と SE の会話を開いて一言送ってもらい、記録の `effort` を見る(R3-1)。
6. `python scripts/lint.py` と、small と medium のテストの全部を通す。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| `medium_test_plugin_layout.py` の「hooks.json の全部の module は claude/hooks にあるファイルを指す」 | medium | R3-1 |
| `medium_test_plugin_layout.py` の「mod の役割の effort は skill task-team-lead の開始の行と同じ」 | medium | R1-1・R3-1 |

### サブタスクの前提

- 2 と 3 は同じマージに入れる。3 は VS Code の画面でしか確かめられないので、分ける。

### 設計への問い

- [x] 利用者が `/agent-config:task-team-qa …` のように打って読ませたターンの、最初の応答に役割の effort が効かない(R3-1 を満たせない)。
  - 確かめたこと(claude 2.1.354 の `claude -p`、`CLAUDE_CODE_ENTRYPOINT=claude-vscode`): 最初の `turn.step` の時点で、会話の記録のファイルは 325 バイトで、打ったコマンドの行がまだ書かれていない。`--effort low` で始めた QA の会話の最初の応答は low のままで、次のターンからは high になった。Skill ツールで読んだ場合は、同じターンの次の応答から効いた。
  - 同じ時点で、`prompt.submit` の `e.command.name`(`agent-config:task-team-qa`)と、`$.session.messages()` の末尾の user の行は、打ったコマンドを持っていた。
  - PG の案: `prompt.submit` のフックを足し、打ったコマンドが役割の skill なら覚え(ほかの入力なら忘れる)、`e.index` が 0 の `turn.step` では、記録から読んだ役割より優先する。2回目以降の応答は、今の設計のまま記録から読む。`$.session.messages()` は応答のたびに会話の全部を受け取るので、勧めない。
  - VS Code の拡張機能での記録の書かれるタイミングは、確かめていない。
  - 答え(SE): フックは足さず、今のコードのままにする。Skill ツールで読むときも、読むと決める最初の応答は役割の決まる前で、打って読ませたときもそれに揃える。影響は会話ごとに1回の応答だけで、`prompt.submit` のフックと優先順位を足すほどではない。R3-1 と仕様に、最初の応答を除くことを書いた。

## 実装

PG の分(手順の 4 と 6)。

- 書いたもの: `claude/hooks/keep_role_effort_in_vscode.ts`、`claude/hooks/hooks.json` の `modules`、`tests/medium_test_plugin_layout.py` の2件。コミット 74422d4。
- `python scripts/lint.py`: 成功。`python -m unittest discover -s tests -p "*test_*.py"`: 330 件成功。
- `claude plugin validate`: 成功。バイト列への変換は `Uint8Array.fromBase64`。推奨の `lib: es2023` の型に無いので、型を書き足して呼ぶ。
- 145 MB の記録を、会話を開いた後の最初の応答の前に読む時間(同じ PC の `claude -p`): 1バイトずつの変換だと 8.3 秒、直した後は 0.32 秒。
- 実際の claude 2.1.354 の `claude -p`、モデルは Sonnet、`Stop`・`Notification` のフックを外したビルドのコピー。記録の `effort`:

| 条件 | 指定した `--effort` | 結果 |
|---|---|---|
| Skill ツールで PG を読んだ会話を VS Code で再開(R3-3 も) | high | low |
| Skill ツールで PG を読んだ同じターンの次の応答 | high | low |
| 打って QA を読んだ会話(最初のターンの応答 / 再開) | low | low(除く) / high |
| `/compact` した PG の会話 | high | low |
| 記録が 12.8 MB で 4 MiB を超える1行がある PG の会話 | high | low |
| skill を読んでいない会話 | medium | medium |
| 環境変数の無い再開 | high | high |
| PG の会話のサブエージェント(本体 / サブエージェント) | high | low / high |
| 1つのプロセスで打って PG を読む → 次の入力 → `/clear` の後 | high | high(除く) → low → high |

- 確かめていないもの: VS Code の拡張機能での動き(手順の 5)。

## レビュー

### 設計レビュー

- [x] R1 は「PG は Opus の low にし、途中で替えない」だが、ADR 0207-1 の理由3は、VS Code で PG の会話を開くと high で動くことを受け入れている。利用者がこの例外に同意したことが「要件」の節に無い。
- [x] ADR 0207-1 は 0170-2 の全体を置き換えるが、0170-2 の状態を「置き換え済み(0207-1)」にすることが設計に無く、0170-2 は「採用」のまま(`claude/skills/task-team-se/adr.md` の、決定を変えるときの行)。
- [x] `vscode.md` の直す2行に ADR 0207-1 の番号を付けることと、`task-team-se/SKILL.md` の直す行に残る 0174-5(除く通知を決めた ADR)をどうするかが、設計に無い(`task-team-se/SKILL.md` の、ADR で決めた所に番号を付ける行)。
- [x] Nit: `task-team/SKILL.md` に足す、利用者のお金が膨らまない目的は原則2の下にあるが、`task-team-lead` と `task-team-se` では、費用の目的は原則1の下にある。
- [x] R3-1: 会話が圧縮されると、mod は役割を見分けられず、PG も PL・SE・QA も既定の effort に戻る。`$.session.messages()` は、圧縮の後は要約と、その後のやり取りだけを返し、`Skill` を呼んだ記録を返さない(2.1.354 で、`task-team-pg` を読ませた会話を `/compact` してから `--resume` し、`toolUses` が空になることを 2026-12-22 に確かめた)。圧縮の後に skill の本文を渡すフック `reinject_team_skills_after_compact.py` は、`Skill` を呼び直さない。手順4の4通りにも、圧縮した会話が無い。
- [x] R3-1: 利用者が `/agent-config:task-team-lead` のように打って読ませた役割は見分けられず、その会話の effort は変わらない。この形では `toolUses` に `Skill` が出ない(同じく 2026-12-22 に確かめた)。R3-1 は「最後に読んだ役割の skill」で、読ませ方を分けていない。
- [x] R3-3: 利用者が選んだ effort が、覚えた最初の `e.effort` と同じだと、選び直したとみなされず、役割の effort で動く。例: 既定が medium の PG の会話は low で動くが、利用者が medium を選んでも low のまま。会話を開いて、最初の一言を送る前に選んだ effort も、最初の値として覚えられ、役割の effort に替わる。
- [x] `docs/specs/plugin.md` は、`hooks.json` が登録するものを、Python で動かすフックだけと書いている。`modules` に mod を足すことが、設計の置くファイルにも仕様にも無い(`task-team-se/SKILL.md` の、振る舞いを変えるときは設計のコミットで仕様を直す行)。足すテスト `medium_test_plugin_layout.py` は、この仕様を確かめるテスト。
- [x] Nit: 役割の effort が、skill `task-team-lead` の行と mod の表の2か所にあり、skill の行だけを変えたときに、mod の表も直すことに気づく手がかりが、skill の側に無い。
- [x] Nit: ADR 0207-3 の前提3が出典にした手引きのページには、`turn.step` で effort を差し替えられることは書かれていない。書いてあるのは、skill `plugin-authoring` の型の定義(`TurnStepInput`)。

### 実装レビュー

- [x] 要件を変えないと直らない: R4 は、VS Code で開いたチームの会話は「いつも」役割の effort で動くと決めているが、「設計への問い」の答えで、R3-1 に、役割の skill を読ませたターンの最初の応答を除く例外が足された。R3・R4 の決定者は利用者で、利用者がこの例外に同意したことが「要件」の節に無い。例: VS Code で PG の skill を打って読ませると、最初の応答だけ、画面の effort で動く。
- [x] Nit: `task-team/SKILL.md` の「探す・読む・調べるだけのサブエージェント」と「レビューをするサブエージェント」のどちらに、`task-team-se/SKILL.md` の「規則の文の所をサブエージェントに1回読ませ」のサブエージェントが入るかが、二通りに読める。後の行に「指摘させる」とはあるが、レビューとは書かれていない。Sonnet の medium で呼ぶと読まれると、R2 の、レビューは Opus の high のままという要件に反する。
- [x] Nit: mod は、会話を開いた後の最初の応答の前に、記録を先頭から読む。この PC で一番大きい 145 MB の記録(PL の会話)では、読み終わるまで 17 秒かかった(2.1.354 の `claude -p` で、mod の読む所だけを動かして 2026-12-22 に測った)。フックが自分の処理に使った時間は約 15 秒で、このときの上限は 40 秒だった。型の定義 `HookBudget` によると、上限が 10 秒のビルドもあり、超えると、その応答は画面の effort で送られる。
