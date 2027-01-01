# 0214-allow-git-restore git restore を、利用者に確かめずに通す

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 通す範囲と「なぜ」を利用者が決める)
- [/] 2. Claude が途中の変更を捨てても、フックで止まらない(依存: 1)(完了条件: R1-1・R2-1・R2-2 に合う)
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

- 要件: `git restore`・`git reset --hard`・`git checkout -- <パス>` を、フックが聞かず、止めない。`git clean` と、ほかの止める操作は、今のまま止める。
- 決定者: 利用者
- なぜ: ふだんの作業は worktree の作業ブランチでするので、その中は、最悪、壊れてもよい。過剰に止められると、夜の間に作業を任せられない。
- 受け入れ条件 R2-1: 3つの操作をフックに渡すと、Bash でも PowerShell でも、何も出さずに終わる。
- 受け入れ条件 R2-2: `git clean` を含む止める操作・設定ファイルの書き換え・force push・`--force-with-lease` の判定は、今と同じ。

### R3 この PC の設定でも止まらない

- 要件: この PC の `~/.claude/settings.json` の元になる、リポジトリ reo-config の `owner/user-settings.json` からも、`git restore`・`git reset --hard`・`git checkout --` の規則を消す。
- 決定者: 利用者
- なぜ: R2 と同じ。残すと、この PC では止まり続ける。
- 受け入れ条件 R3-1: reo-config のインストールの後、`~/.claude/settings.json` の `permissions` に、この3つの操作の規則が無く、ほかの規則は残っている。

## 設計

### ADR

- `docs/adr/0214-1-temporary-changes-may-be-discarded.md`(R1)
- `docs/adr/0214-2-allow-discarding-worktree-changes.md`(R2・R3)

### 置くファイルと名前・データ

SE が書く規則の文(R1)

- `claude/rules/CLAUDE.md` と `claude/hooks/admin_repo_rules.md` の見出し「目的: 消したもの・書き換えたものは、いつでも元に戻せる」を、次の文に置き換える。
  `## 目的: 成果物と利用者のファイルは、消しても書き換えても元に戻すことができ、作業の途中で Claude がした一時的な変更は、利用者に確かめずに捨てられる(ADR 0214-1)`
- リポジトリ直下の `CLAUDE.md` の「全体の CLAUDE.md の安全の原則には、deny とフックに届く前に安全な行動を選ばせる文だけを置く。」を、次の文に置き換える。
  `- 全体の CLAUDE.md の安全の原則には、deny とフックに届く前に安全な行動を選ばせる文と、利用者に確かめずに消してよいファイルや変更を示す文だけを置く。(ADR 0214-1)`

利用者が消すもの(R2・R3)。Claude は消さない

- `claude/hooks/block_irreversible_operations.py` の `DENY` と `ASK` から、`git reset --hard`・`git checkout --`・`git restore` の5行。`ASK` は空の組になる。
- reo-config の作業用のフォルダ `C:/Users/Reo/dev/projects/reo-config/.claude/worktrees/0214-allow-git-restore`(ブランチ `claude/0214-allow-git-restore`。仕様は直し済み)の `owner/user-settings.json` の `permissions` から、同じ3つの操作の5行。

PG が直すもの(R2)。フックと設定のファイルには触らない

- `tests/test_block_irreversible_operations.py`: 下のテスト一覧
- `README.md` の 25 行目: 例の `git reset --hard` を `git clean` に替える。

### 手順

1. SE が、規則の文の3か所を直してコミットする(R1)。目的の文は、番号を除いて `claude/skills/prompt-structure/ask_rule_line_meaning_in_fresh_sessions.py` で新しい3つのセッションに読ませ、R1-1 を確かめる(2027-01-01 に設計の文で走らせ、3つとも R1-1 のとおりに答えた。文を変えたら、もう一度走らせる)。
2. 利用者が、フックと設定の行を消すコマンドを走らせる(R2・R3)。済み(agent-config の d19cc01、reo-config の 86684fd)。
3. PG が、テストと README を直してコミットし、push する(R2)。利用者が行を消すまで、足したテストは失敗する。
4. QA の承認と CI の成功の後、利用者が、agent-config、reo-config の順に、マージと反映のコマンドを走らせる(R2・R3)。
5. SE が、この PC の `~/.claude/settings.json` を読んで R3-1 を確かめ、試し用のリポジトリで `git restore` を走らせ、聞かれないことを確かめる(R2・R3)。

### テスト一覧

`tests/test_block_irreversible_operations.py`

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| 足す: 変更を捨てる git の操作は何も出さない(ADR 0214-2)。`git restore x`・`git reset --hard`・`git checkout -- x` を、Bash と PowerShell の両方で | small | R2-1 |
| 直す: `test_止める例` から `git reset --hard` を除き、Bash の `git stash drop` を足す | small | R2-2 |
| 直す: `test_止める規則と聞く規則の両方に当たれば止める` の例を `git push --force-with-lease; rm -r y` にする | small | R2-2 |
| 直す: `test_force_pushは書き方に関わらず止めて当たった引数を理由に書く` から `git restore x; git push -f` を除く | small | R2-2 |
| 消す: `test_聞く例` | - | - |

reo-config にはテストを足さない。行を消すだけで、後の変更で戻るおそれが小さく、R3-1 は手順5で確かめる。

### サブタスクの前提

## 実装

- 直したもの: `tests/test_block_irreversible_operations.py`(テスト一覧の5行)と `README.md` の 25 行目。フックと設定のファイルには触っていない。
- small と medium の全部(`python -m unittest discover -s tests -p "*test_*.py"`): 318 件が成功。
- `python scripts/lint.py`: 成功。

## レビュー

設計レビュー(1回目)

- [x] 仕様と ADR 0214-2 が、今の判定と食い違う。仕様(agent-config の `docs/specs/block_irreversible_operations.py.md` の8行目と、reo-config の `docs/specs/user-settings.json.md` の12行目)は、シェルを限らずに `git stash drop`・`git stash clear` を止めると書き、ADR 0214-2 の「決めたこと」は「今のまま止める」と書く。止める規則があるのは Bash だけで、フックに PowerShell の `git stash drop`・`git stash clear` を渡すと何も出さない(ADR 0146-1 の前提3にも同じ事実がある)。R2-2 は判定を今と同じにする要件なので、合わせるのは文書の方。
- [x] 受け入れ条件 R1-1 を確かめる行が、設計に無い。手順にもテスト一覧にも、目的の文だけを新しい3つのセッションに読ませて答えを見る所が無く、手順5は R2・R3 しか確かめない。
- [x] (安全の原則に関わるので、修正は頼まず SE に通知)目的の文の後半「一時的な変更は、利用者に確かめずに捨てられる」が、リポジトリの CLAUDE.md の「全体の CLAUDE.md の安全の原則には、deny とフックに届く前に安全な行動を選ばせる文だけを置く」とぶつかる。この後半は、安全な行動を選ばせる文でなく、確かめずにしてよいことを言う文。設計と ADR 0214-1 は、この規則に触れていない。

再レビュー: 上の3件は、どれも直っている。

1回目の後に変わった範囲(worktree の中の `git clean` を通す判定)のレビュー

- [x] (安全の原則に関わるので、修正は頼まず SE に通知)設計のとおりに `trail_of` を振る舞いを変えずに使うと、カレントフォルダが worktree のとき、元のフォルダを消す `git clean` が通り、R2-2 と、仕様の「行き先の読めないフォルダを移るコマンドがあるときは止める」に反する。設計のとおりの判定を試作して、Bash と PowerShell の両方で確かめた。`<元>` は元のフォルダ。
  - 行き先をシェルが展開する書き方: `cd "$MAIN" && git clean -fd`・`cd ~/dev/projects/agent-config && git clean -fd`・`cd "$(git rev-parse --git-common-dir)/.." && git clean -fd`。`$MAIN` や `~` を文字のまま worktree の下のフォルダと読み、上にたどって worktree の `.git` を見つける。`trail_of` が None を返すのは、行き先が無いときだけ。
  - フォルダを移るコマンドが、区切った1つの先頭に無い書き方: `(cd <元> && git clean -fd)`・`{ cd <元> && git clean -fd; }`・`if …; then cd <元>; git clean -fd; fi`・`& { Set-Location <元>; git clean -fd }`。`trail_of` は `cd` に気づかない。
  - 上の2つの書き方は、どれも今のフックが止めている。`git -C "$MAIN" clean -fd` と `git -C ~/… clean -fd` は今も通るが、`-C` をたどると書いた仕様に反して、通ったままになる。
  - テスト一覧の「worktree の外の git clean は止め」の例には、どちらの書き方も無い。
- [x] Nit: 設計が使うと書く `split_commands` は、`&` で区切らない。区切った数だけで「1つだけ」を見ると、カレントフォルダが worktree のとき、`git clean -n & git -C <元> clean -fd` が通り、仕様の「走らせるコマンドが `git clean` 1つだけ」に反する(判定を試作して確かめた。今のフックは止めている)。

再レビュー: 直っている。新しい判定を試作し、指摘の書き方が Bash と PowerShell の両方で全部止まり、worktree の中で単独で走らせる `git clean` が通ることを確かめた。設計を承認する。

実装レビュー

- [ ] Nit: 設計を承認した後に、要件 R2・R3 と設計が、worktree の中の `git clean` も止めたままにする形に変わった。1回目の設計レビューで見た範囲に戻っていて、止める操作が増える向きなので、中身に問題は無い。ただ、利用者が `git clean` を止めたままにすると知っているかは、チケットから分からない。
- [ ] Nit: フックの `ASK` は空の組になり、`ASK` の上のコメント・`ASK_REASON`・`judge` で `ASK` を見る3行は、使われないまま残る。テストのファイルの1行目の「元に戻せないことがある操作を聞くテスト」も、今は聞く操作と合わない。
- [ ] Nit: フックの規則の並びに、変更を捨てる git の操作を外した決定の番号(ADR 0214-2)が無い。

直さないと承認できない指摘は無い。フックの判定・設定の残りの行・テスト・README は、設計とテスト一覧のとおり。code-review の指摘は無し。作業ブランチの CI は成功(5a93a3d)。実装を承認する。
