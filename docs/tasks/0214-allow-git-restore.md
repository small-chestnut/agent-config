# 0214-allow-git-restore git restore を、利用者に確かめずに通す

ステータス: 設計レビュー中
PC: Reo-Desktop

## 進捗

- 利用者待ち: 止める操作を「作業用の worktree の外に及ぶもの」に絞り、進めてよいかの答え [0214-allow-git-restore SE](#local_2ee82d02-e61d-4eeb-bc5d-7c1cd066fc35)
- [x] 1. やり方を決める(完了条件: 通す範囲と「なぜ」を利用者が決める)
- [ ] 2. Claude が途中の変更を捨てても、フックで止まらない(依存: 1)(完了条件: R1-1・R2-1・R2-2 に合う)
- [ ] 3. この PC の設定でも止まらない(依存: 2)(完了条件: R3-1 に合う)

## ゴール

成果物ができる前の一時的な変更を Claude が捨てるときに、作業が止まらない。

範囲外: `git push --force-with-lease` と設定ファイルの書き換えを利用者に聞く規則は変えない。

## 要件

### R1 成果物は守り、一時的な変更は自由に捨てられる

- 要件: 全体の CLAUDE.md の安全の原則の下の目的「消したもの・書き換えたものは、いつでも元に戻せる」を、成果物は失われないように守り、成果物ができる前の一時的な変更は Claude が自由に捨ててよい、という内容に直す。
- 決定者: 利用者
- なぜ: 成果物が消えるのは困るが、成果物ができる前の一時的な変更を捨てるのは好きにすればよい。困るのは破壊的な操作だけで、過剰に止められると、夜の間に作業を任せられない。
- 受け入れ条件 R1-1: 目的の文だけを読んだ新しい3つのセッションが、成果物は元に戻せるようにし、途中の一時的な変更は利用者に確かめずに捨ててよい、と答える。

### R2 作業ツリーの変更を捨てる git の操作で止まらない

- 要件: Claude が `git restore`・`git reset --hard`・`git checkout -- <パス>` を走らせても、フックが聞かず、止めない。`git clean` と、Bash の `git stash drop`・`git stash clear` は、今のまま止める。
- 決定者: 利用者
- なぜ: R1 と同じ。
- 受け入れ条件 R2-1: 3つの操作をフックに渡すと、Bash でも PowerShell でも、何も出さずに終わる。
- 受け入れ条件 R2-2: 止める操作・設定ファイルの書き換え・force push・`--force-with-lease` の判定は、今と同じ。

### R3 この PC の設定でも止まらない

- 要件: この PC の `~/.claude/settings.json` の元になる、リポジトリ reo-config の `owner/user-settings.json` からも、同じ3つの操作の規則を消す。
- 決定者: 利用者
- なぜ: R1 と同じ。残すと、この PC では止まり続ける。
- 受け入れ条件 R3-1: reo-config のインストールの後、`~/.claude/settings.json` の `permissions` に `git restore`・`git reset --hard`・`git checkout` の規則が無く、`git clean`・`git stash drop`・`git stash clear` の規則は残っている。

### 決まっていない問い

- 止める操作の基準を「作業用の worktree の外に及ぶもの」にするか。利用者がこの基準の案を見せた。この基準なら、worktree の中の `git clean` も通し、元のフォルダの `git clean` は止めたままにする。
- リポジトリの CLAUDE.md の「全体の CLAUDE.md の安全の原則には、deny とフックに届く前に安全な行動を選ばせる文だけを置く」を、守らなくてよいものを示す文も置けるように直すか。

## 設計

### ADR

- `docs/adr/0214-1-temporary-changes-may-be-discarded.md`(R1)
- `docs/adr/0214-2-allow-discarding-worktree-changes.md`(R2・R3)

### 置くファイルと名前・データ

SE が書く規則の文(R1)。どちらも見出しの1行だけを、次の文に置き換える。

`## 目的: 成果物と利用者のファイルは、消しても書き換えても元に戻すことができ、作業の途中で Claude がした一時的な変更は、利用者に確かめずに捨てられる(ADR 0214-1)`

- `claude/rules/CLAUDE.md` の見出し「目的: 消したもの・書き換えたものは、いつでも元に戻せる」
- `claude/hooks/admin_repo_rules.md` の同じ見出し

PG が直すもの(R2)

- `claude/hooks/block_irreversible_operations.py`(仕様は `docs/specs/block_irreversible_operations.py.md`。直し済み)
  - `DENY`(22〜47 行): `Bash(git reset --hard*)`・`Bash(git checkout -- *)`・`PowerShell(git reset --hard*)` を消す。上のコメントに、作業ツリーの変更を捨てる git の操作は止めないことと「(ADR 0214-2)」を足す。
  - `ASK`(49〜53 行)と `ASK_REASON` を消す。
  - `judge`(135〜153 行): `ASK` を見る3行を消す。残る順は今と同じ。
- `tests/test_block_irreversible_operations.py`(1〜8 行の説明と、32〜97 行のテスト): 下のテスト一覧。
- `README.md` の 25 行目: 例の `git reset --hard` を `git clean` に替える。

PG が直すもの(R3)。reo-config の作業用のフォルダ `C:/Users/Reo/dev/projects/reo-config/.claude/worktrees/0214-allow-git-restore`(ブランチ `claude/0214-allow-git-restore`。仕様 `docs/specs/user-settings.json.md` は直し済み)

- `owner/user-settings.json` の `permissions`: `deny` から `Bash(git reset --hard*)`・`Bash(git checkout -- *)`・`PowerShell(git reset --hard*)`、`ask` から `Bash(git restore *)`・`PowerShell(git restore *)` の、合わせて5行を消す。ほかの行は変えない。

### 手順

1. SE が、規則の文の2つの見出しを直してコミットする(R1)。見出しの文は、番号の「(ADR 0214-1)」を除いて `claude/skills/prompt-structure/ask_rule_line_meaning_in_fresh_sessions.py` で新しい3つのセッションに読ませ、R1-1 を確かめる(2027-01-01 に設計の文で走らせ、3つとも R1-1 のとおりに答えた。文を変えたら、もう一度走らせる)。
2. PG が、agent-config の PG の分を、テストから先に直してコミットし、push する(R2)。
3. PG が、reo-config の PG の分を直し、そのフォルダで small と medium のテストと `python scripts/lint.py` を通してから、コミットして push する(R3)。`~/.claude/settings.json` は直接書き換えない。
4. QA の承認の後、SE が agent-config をマージしてインストールし、次に reo-config を同じ規約でマージしてインストールする(R2・R3)。
5. SE が、この PC の `~/.claude/settings.json` を読んで R3-1 を確かめ、試し用のリポジトリで Claude に `git restore` を走らせ、聞かれないことを確かめる(R2・R3)。

### テスト一覧

`tests/test_block_irreversible_operations.py`

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| 足す: 作業ツリーの変更を捨てる git の操作は何も出さない(ADR 0214-2)。`git restore x`・`git restore --staged x`・`git reset --hard`・`git checkout -- x` を、Bash と PowerShell の両方で | small | R2-1 |
| 直す: `test_止める例` から `git reset --hard` を除き、`git stash drop` を足す | small | R2-2 |
| 直す: `test_止める規則と聞く規則の両方に当たれば止める` の例を `git push --force-with-lease; rm -r y` にする | small | R2-2 |
| 直す: `test_force_pushは書き方に関わらず止めて当たった引数を理由に書く` から `git restore x; git push -f` を除く | small | R2-2 |
| 消す: `test_聞く例` | - | - |

reo-config にはテストを足さない。5行を消すだけで、後の変更で戻るおそれが小さく、R3-1 は手順5で確かめる。

### サブタスクの前提

## 実装

## レビュー

設計レビュー(1回目)

- [x] 仕様と ADR 0214-2 が、今の判定と食い違う。仕様(agent-config の `docs/specs/block_irreversible_operations.py.md` の8行目と、reo-config の `docs/specs/user-settings.json.md` の12行目)は、シェルを限らずに `git stash drop`・`git stash clear` を止めると書き、ADR 0214-2 の「決めたこと」は「今のまま止める」と書く。止める規則があるのは Bash だけで、フックに PowerShell の `git stash drop`・`git stash clear` を渡すと何も出さない(ADR 0146-1 の前提3にも同じ事実がある)。R2-2 は判定を今と同じにする要件なので、合わせるのは文書の方。
- [x] 受け入れ条件 R1-1 を確かめる行が、設計に無い。手順にもテスト一覧にも、目的の文だけを新しい3つのセッションに読ませて答えを見る所が無く、手順5は R2・R3 しか確かめない。
- [ ] (安全の原則に関わるので、修正は頼まず SE に通知)目的の文の後半「一時的な変更は、利用者に確かめずに捨てられる」が、リポジトリの CLAUDE.md の「全体の CLAUDE.md の安全の原則には、deny とフックに届く前に安全な行動を選ばせる文だけを置く」とぶつかる。この後半は、安全な行動を選ばせる文でなく、確かめずにしてよいことを言う文。設計と ADR 0214-1 は、この規則に触れていない。
