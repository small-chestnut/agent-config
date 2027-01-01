# 0214-allow-git-restore git restore を、利用者に確かめずに通す

ステータス: 利用者の操作待ち(フックと deny の規則を緩める変更)
PC: Reo-Desktop

## 進捗

- 利用者待ち: 「PG が直すもの」の R2 と R3 を、利用者が自分で直すか、この変更をやめるかを決める。Claude 自身を止める安全フックと permissions の deny を緩める変更は、組み込みの規則で、利用者に頼まれても Claude が行えない。[0214-allow-git-restore SE](#local_2ee82d02-e61d-4eeb-bc5d-7c1cd066fc35)
- [x] 1. やり方を決める(完了条件: 通す範囲と「なぜ」を利用者が決める)
- [/] 2. Claude が途中の変更を捨てても、フックで止まらない(依存: 1)(完了条件: R1-1・R2-1・R2-2・R2-3 に合う)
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

### R2 作業用の worktree の外に及ぶ操作だけを止める

- 要件: `git restore`・`git reset --hard`・`git checkout -- <パス>` と、作業用の worktree の中で単独で走らせる `git clean` を、フックが聞かず、止めない。ほかの `git clean` と、ほかの止める操作は、今のまま止める。
- 決定者: 利用者
- なぜ: ふだんの作業は worktree の作業ブランチでするので、その中は、最悪、壊れてもよい。過剰に止められると、夜の間に作業を任せられない。
- 受け入れ条件 R2-1: `git restore`・`git reset --hard`・`git checkout -- <パス>` をフックに渡すと、Bash でも PowerShell でも、何も出さずに終わる。
- 受け入れ条件 R2-2: `git clean` は、worktree をカレントフォルダにして単独で走らせれば何も出さず、元のフォルダで走るか、走るフォルダが確かでない書き方なら止まり、理由に代わりの手が出る。
- 受け入れ条件 R2-3: ほかの止める操作・設定ファイルの書き換え・force push・`--force-with-lease` の判定は、今と同じ。

### R3 この PC の設定でも止まらない

- 要件: この PC の `~/.claude/settings.json` の元になる、リポジトリ reo-config の `owner/user-settings.json` からも、`git restore`・`git reset --hard`・`git checkout --`・`git clean` の規則を消す。
- 決定者: 利用者
- なぜ: R2 と同じ。残すと、この PC では止まり続ける。
- 受け入れ条件 R3-1: reo-config のインストールの後、`~/.claude/settings.json` の `permissions` に、この4つの操作の規則が無く、ほかの規則は残っている。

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

PG が直すもの(R2)

- `claude/hooks/block_irreversible_operations.py`(仕様は `docs/specs/block_irreversible_operations.py.md`。直し済み)
  - `DENY`(22〜47 行): `git reset --hard`・`git checkout --`・`git clean` の5行を消す。上のコメントに「作業用の worktree の外に及ぶ操作だけを止める。(ADR 0214-2)」を足す。
  - `ASK`(49〜53 行)・`ASK_REASON` と、`judge` の `ASK` を見る3行を消す。
  - `git clean` を止めるかを、`git_command_args.py` の `split_commands`・`git_args`・`tokens_of` と、イベントの `cwd` から判定する関数を足し、`judge` で `DENY` の次に見る。通す条件は仕様のとおり。`cd` や `-C` の行き先はたどらない。`split_commands` は `&` で区切らないので、`tokens_of` でリダイレクトを除いた後のトークンに `&` が残っていれば止める。
  - 止める理由の文字列(AI が読む文。一字一句このまま)

    ```text
    `git clean` を通すのは、作業用の worktree をカレントフォルダにして、`git clean` 1つだけを走らせるとき。ほかは、元のフォルダの利用者のファイルを消しうるので止めた。worktree の中を掃除するなら、そこへ移ってから、`-C` もほかのコマンドも付けずに走らせ直す。ほかの所で消すなら `trash` を使う。
    ```

- `README.md` の 25 行目: 「フォルダごとの削除や `git reset --hard` などを止める」を「フォルダごとの削除や、作業用の worktree の外の `git clean` などを止める」に替える。

PG が直すもの(R3)。reo-config の作業用のフォルダ `C:/Users/Reo/dev/projects/reo-config/.claude/worktrees/0214-allow-git-restore`(ブランチ `claude/0214-allow-git-restore`。仕様 `docs/specs/user-settings.json.md` は直し済み)

- `owner/user-settings.json` の `permissions`: `deny` から `Bash(git reset --hard*)`・`Bash(git checkout -- *)`・`Bash(git clean*)`・`PowerShell(git reset --hard*)`・`PowerShell(git clean*)`、`ask` から `Bash(git restore *)`・`PowerShell(git restore *)` の、合わせて7行を消す。ほかの行は変えない。

### 手順

1. SE が、規則の文の3か所を直してコミットする(R1)。目的の文は、番号を除いて `claude/skills/prompt-structure/ask_rule_line_meaning_in_fresh_sessions.py` で新しい3つのセッションに読ませ、R1-1 を確かめる(2027-01-01 に設計の文で走らせ、3つとも R1-1 のとおりに答えた。文を変えたら、もう一度走らせる)。
2. PG が、agent-config の PG の分を、テストから先に直してコミットし、push する(R2)。
3. PG が、reo-config の PG の分を直し、そのフォルダで small と medium のテストと `python scripts/lint.py` を通してから、コミットして push する(R3)。`~/.claude/settings.json` は直接書き換えない。
4. QA の承認の後、SE が agent-config をマージしてインストールし、その後に reo-config を同じ規約でマージしてインストールする(R2・R3)。逆の順にすると、元のフォルダの `git clean` を止めるものが無い間ができる。
5. SE が、この PC の `~/.claude/settings.json` を読んで R3-1 を確かめ、試し用のリポジトリとその worktree で `git restore` と `git clean` を走らせ、R2-1・R2-2 のとおりになることを確かめる(R2・R3)。

### テスト一覧

`tests/test_block_irreversible_operations.py`

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| 足す: 変更を捨てる git の操作は何も出さない(ADR 0214-2)。`git restore x`・`git reset --hard`・`git checkout -- x` を、Bash と PowerShell の両方で | small | R2-1 |
| 直す: `test_止める例` から `git reset --hard` と `git clean -fd` を除き、Bash の `git stash drop` を足す | small | R2-3 |
| 直す: `test_止める規則と聞く規則の両方に当たれば止める` の例を `git push --force-with-lease; rm -r y` にする | small | R2-3 |
| 直す: `test_force_pushは書き方に関わらず止めて当たった引数を理由に書く` から `git restore x; git push -f` を除く | small | R2-3 |
| 消す: `test_聞く例` | - | - |

`tests/medium_test_block_irreversible_operations.py`(新しいファイル。一時フォルダに、`.git` がフォルダの元のフォルダと、`.git` がファイルの worktree を置く)

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| worktree の中で単独で走らせる git clean は通す(ADR 0214-2)。cwd が worktree の `git clean -fd`・リダイレクト付き・cwd が worktree の下のフォルダ | medium | R2-2 |
| ほかの git clean は止め、理由に代わりの手を書く。cwd が元のフォルダ・`.git` の無いフォルダ。cwd が worktree で、`cd "$MAIN" && git clean -fd`・`(cd <元> && git clean -fd)`・`git -C <元> clean -fd`・`git --work-tree=<元> clean -fd`・`git clean -fd $(git -C <元> clean -fd)`・`git clean -n & git -C <元> clean -fd` | medium | R2-2 |

reo-config にはテストを足さない。7行を消すだけで、後の変更で戻るおそれが小さく、R3-1 は手順5で確かめる。

### サブタスクの前提

## 実装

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
