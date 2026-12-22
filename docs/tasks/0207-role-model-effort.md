# 0207-role-model-effort 役割ごとのモデルと effort を見直す

ステータス: 設計レビュー中
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 役割ごとのモデルと effort を利用者が決め、設計に進めると言う)
- [ ] 2. チームが新しいモデルと effort で始まる(依存: 1)(完了条件: skill `task-team-lead`・`task-team-se`・`task-team` の文が R1・R2 のとおりで、QA が承認し、既定のブランチに入って、この PC にインストールされている)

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

## 設計

### ADR

- `docs/adr/0207-1-fixed-model-and-effort-by-role.md`(R1)
- `docs/adr/0207-2-lookup-subagents-on-sonnet-medium.md`(R2)

### 置くファイルと名前・データ

変えるのは規則の文だけで、コードとテストは変えない。文は SE が書く。

- `claude/skills/task-team-lead/SKILL.md`(R1)
  - 目的「チームの数・モデル・追加の使用料で…」の見出しの ADR 番号 0170-2 を 0207-1 にする。
  - 「SE と QA は最新の Opus の high、PG は最新の Sonnet の high で開始し…」の行を、次にする: 「SE と QA は最新の Opus の high、PG は最新の Opus の low で開始し、利用者が頼まない限り、途中で替えない。(ADR 0206-1・0207-1)」
- `claude/skills/task-team-lead/vscode.md`(R1)
  - 開始のコマンドの `--effort high` を `--effort <SKILL.md でその役割に決めた effort>` にする。
  - `modelSettings` を確かめる行の「役割に決めたモデルのどれかの `effortLevel` が high でなければ」を「SE と QA に決めたモデルの `effortLevel` が high でなければ」にし、「そのモデルのチームの会話が high で動かない」を「PL・SE・QA の会話が high で動かない」にする。
- `claude/skills/task-team-se/SKILL.md`(R1)
  - 「1人で実装しないタスクは、設計を書き終えたら、設計レビューをするかを PL に通知し…」の行から、PL への通知を除く。通知は、PL が QA のモデルを替えるためだけのものだった(ADR 0174-5)。
- `claude/skills/task-team/SKILL.md`(R2)
  - 原則2 の終わりに、目的「サブエージェントの使用量で、利用者のお金が膨らまず、成果物の質も落ちない」を足し、その下に規則を置く: 「探す・読む・調べるだけのサブエージェントは、Agent の引数の `model` を `sonnet`、`effort` を `medium` にして呼び、レビューをするサブエージェントと、`web-fetch`・`claude-code-guide` は、どちらも指定せずに呼ぶ。(ADR 0207-2)」

### 手順

1. 上の文を書き、足す・直す規則の行を `ask_rule_line_meaning_in_fresh_sessions.py` で3つの新しいセッションに読ませ、答えた意味が書いた意図と合うまで直す(R1-1・R1-2・R2-1)。
2. `git grep -n -E "Sonnet|sonnet|設計レビューをするかを" -- claude` で、役割に Sonnet を割り当てる文と、QA を替える手順が残っていないことを確かめる(R1-1)。
3. 引数 `model: sonnet`・`effort: medium` でサブエージェントを1つ呼び、エラーなく動くことを確かめる(R2-1)。
4. `python scripts/lint.py` と、small と medium のテストの全部を通す。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| 足すテストも消すテストも無い(コードを変えない) | - | - |

### サブタスクの前提

- 規則の文だけの変更で、QA が承認した後のマージとインストールまでを、1つのサブタスクにする。

## 実装

## レビュー

### 設計レビュー

- [ ] R1 は「PG は Opus の low にし、途中で替えない」だが、ADR 0207-1 の理由3は、VS Code で PG の会話を開くと high で動くことを受け入れている。利用者がこの例外に同意したことが「要件」の節に無い。
- [ ] ADR 0207-1 は 0170-2 の全体を置き換えるが、0170-2 の状態を「置き換え済み(0207-1)」にすることが設計に無く、0170-2 は「採用」のまま(`claude/skills/task-team-se/adr.md` の、決定を変えるときの行)。
- [ ] `vscode.md` の直す2行に ADR 0207-1 の番号を付けることと、`task-team-se/SKILL.md` の直す行に残る 0174-5(除く通知を決めた ADR)をどうするかが、設計に無い(`task-team-se/SKILL.md` の、ADR で決めた所に番号を付ける行)。
- [ ] Nit: `task-team/SKILL.md` に足す、利用者のお金が膨らまない目的は原則2の下にあるが、`task-team-lead` と `task-team-se` では、費用の目的は原則1の下にある。
