# agent-config

Claude Code(Anthropic の、コードを書く AI エージェント)の設定一式。誰にでも寄与する部分は Claude Code のプラグイン `agent-config` にして、このリポジトリから配る。プラグインを入れると、どのリポジトリでも効く。

## 何がしたいか

新しいシステムを作り始めるとき、そのリポジトリの設定を作りこまなくても、すぐに AI と開発を始められるようにする。大事にする順に、次の3つ。

1. **安全**: AI の操作で、取り返しのつかない損失を出さない。
2. **人が楽につかめる**: AI の出力は、人が読み切れる量を越えてきている。開発の速さは、人が AI の出力の概要を早く正確につかめるかで決まるので、人が読む負担を下げる。
3. **AI が手戻りなく進む**: AI が、要るものだけを読み、自分で確かめてから作業を終える。

## 版

1.0.1(2026-12-14)。1.0.0 の後は、規則を足す・直すのは、頼まれたときと、同じ問題でお金か時間を2回失ったときだけにし、1回目は検討待ちのチケットに1行で残す(全体の CLAUDE.md・ADR 0170-7)。

## 今ある機能

フックは、Claude が操作をする前や後に、自動で実行されるスクリプト。`claude/` の下がプラグインの中身。フックとスクリプトの詳しい振る舞いは [docs/specs/](docs/specs/)、決めた理由は [docs/adr/](docs/adr/) にある。

### 取り返しのつかない操作を止める

| 機能 | ファイル |
|---|---|
| フォルダごとの削除や `git clean` などを止める | [block_irreversible_operations.py](claude/hooks/block_irreversible_operations.py) |
| Claude Code の設定ファイルの書き換えは、止めずに利用者に確かめる | [block_irreversible_operations.py](claude/hooks/block_irreversible_operations.py) |
| 削除するときは、ゴミ箱に入れさせる | [CLAUDE.md](claude/rules/CLAUDE.md) |
| リモートの履歴を消す push(強制 push など)を止める | [block_irreversible_operations.py](claude/hooks/block_irreversible_operations.py) |

### どのリポジトリでも、同じ規約で作業させる

| 機能 | ファイル |
|---|---|
| 安全・返答の書き方・設計・テスト・用語の規約を、セッションの始めと圧縮の後に毎回読ませる | [CLAUDE.md](claude/rules/CLAUDE.md)・[load_global_rules.py](claude/hooks/load_global_rules.py) |
| テストや CLAUDE.md を扱うときだけ要る規約を、そのときだけ読ませる | [test-size](claude/skills/test-size/SKILL.md)・[claude-md](claude/skills/claude-md/SKILL.md) |
| Windows で、文字コード・改行・日本語の扱いの違いによる手戻りを防ぐ事実を、Windows のときだけ毎回読ませる | [windows.md](claude/rules/windows.md) |
| AI が作った言葉や直訳の言葉を、普段使われる言葉に置き換えさせる | [output-styles/agent-config.md](claude/output-styles/agent-config.md) |

### 作業の種類ごとの手順を、要るときだけ読ませる(skill)

| 機能 | ファイル |
|---|---|
| 会話の中に図を描く | [draw-figure](claude/skills/draw-figure/SKILL.md) |
| 画面が変わる提案で、変更後の画面のモックアップを見せる | [ui-mockup](claude/skills/ui-mockup/SKILL.md) |
| ボタンやエラーメッセージの言葉を、公開されているガイドラインから選ぶ | [ui-text](claude/skills/ui-text/SKILL.md) |
| 専門外の人に、仕組みを面白く分かりやすく説明する文章を書く | [explain-to-non-experts](claude/skills/explain-to-non-experts/SKILL.md) |
| ソースを、業務のまとまりごとのフォルダに置く | [module-layout](claude/skills/module-layout/SKILL.md) |
| 今あるソースを、業務のまとまりごとのフォルダに組み替える | [restructure-modules](claude/skills/restructure-modules/SKILL.md) |
| 機能の仕様を、決まった形式で書く | [write-spec](claude/skills/write-spec/SKILL.md) |
| AI への指示を、何のためかから順に導いて書く | [prompt-structure](claude/skills/prompt-structure/SKILL.md) |

### 1つのタスクを、AI の開発チームで進める(task-team)

人が PL の役の AI に話しかけると、タスクごとに、SE・PG・QA の役の AI が別々のセッションで動き始める。要件・設計・進み具合は、タスクごとに1つのファイル(チケット)に書き、リポジトリに置く。Claude のデスクトップアプリが要る。

| 機能 | ファイル |
|---|---|
| 役割の分担と、役割の間の連絡の決まり | [task-team](claude/skills/task-team/SKILL.md) |
| PL: 話をタスクにしてチームを作り、終わったチームを閉じる。チケットは状況を読むだけで、git には触らない | [task-team-lead](claude/skills/task-team-lead/SKILL.md) |
| SE: タスクのチケットを作って番号を振り、人に要件を聞き、設計と、決めた理由の記録(ADR)と、規則の文(AI への指示)を書く。利用者が中身を決めない小さなタスクは、1人で実装まで進める。終えたタスクを既定のブランチにマージし、マージの後の CI を確かめ、作業ブランチを消す | [task-team-se](claude/skills/task-team-se/SKILL.md)・[task_git.py](claude/skills/task-team-se/task_git.py) |
| PG: テストを先に書いて、コードを実装する。規則の文は書かない | [task-team-pg](claude/skills/task-team-pg/SKILL.md) |
| QA: 実装(大きな変更では設計も)を、書いた本人とは別のセッションでレビューする。規則の文は、編集者として、要件との食い違いと伝わりにくい所を指摘する | [task-team-qa](claude/skills/task-team-qa/SKILL.md) |
| VS Code の左に、デスクトップアプリの一覧と同じ並びと点のチームの一覧を出し、前に出ている会話のセッションの書き換えを、会話の右のエディタに出す | [vscode-team-list](claude/vscode-team-list/) |
| チケットを、作業するリポジトリの書き方に合わせる | [repo-ticket-format.md](claude/skills/task-team/repo-ticket-format.md) |
| チケットをコミットしたら、自動で push する | [push_after_ticket_commit.py](claude/hooks/push_after_ticket_commit.py) |
| 役割の手順を読んだときと、役割の会話が長くなって要約に置き換わったときに、要る手順を読ませる。PL の会話が要約に置き換わった直後には、今あるチームを一覧とチケットから確かめ直させる | [add_team_skill_to_team_roles.py](claude/hooks/add_team_skill_to_team_roles.py)・[reinject_team_skills_after_compact.py](claude/hooks/reinject_team_skills_after_compact.py) |
| PL の会話が要約に置き換わるときに、終わったタスクの話を要約に残させない | [drop_closed_tasks_from_pl_summary.py](claude/hooks/drop_closed_tasks_from_pl_summary.py) |
| 新しいタスクの会話を、git のコマンドで作った作業フォルダ(git worktree)で開こうとしたら止めて、アプリに作らせる(フォルダを信頼するかを、利用者が聞かれないようにする) | [block_session_in_git_worktree.py](claude/hooks/block_session_in_git_worktree.py) |
| 利用者が話しかけるたびに、会話のコンテキストの使用量を Claude に伝え、話題を分けるかを測った量で決めさせる | [show_context_usage.py](claude/hooks/show_context_usage.py) |
| SE のセッションのピン留めと、終わったセッションの後片付けを、忘れないよう PL に知らせる | [remind_pin_after_starting_se.py](claude/hooks/remind_pin_after_starting_se.py)・[remind_stop_tasks_after_archive_refused.py](claude/hooks/remind_stop_tasks_after_archive_refused.py) |
| 利用者が GitHub の管理者のリポジトリ(リモートが無いものも含む)でだけ、セッションの始めに、管理者のリポジトリでの規則を読ませる | [load_admin_repo_rules.py](claude/hooks/load_admin_repo_rules.py) |
| VS Code で開いたチームの会話を、画面に出る effort に関係なく、役割に決めた effort で動かす | [keep_role_effort_in_vscode.ts](claude/hooks/keep_role_effort_in_vscode.ts) |
| VS Code の中のセッションが利用者を待つと、Windows の通知で知らせる | [notify_user_in_vscode.py](claude/hooks/notify_user_in_vscode.py) |

### 配る

| 機能 | ファイル |
|---|---|
| md の ADR の番号を消したプラグインを作る | [build_plugin.py](scripts/build_plugin.py) |
| main に push するたびに、作ったプラグインをブランチ `plugin` に置く | [test.yml](.github/workflows/test.yml) |
| ほかのリポジトリで、プラグインのインストールだけで使えるようにする | [marketplace.json](.claude-plugin/marketplace.json)・[plugin.json](claude/.claude-plugin/plugin.json)・[hooks.json](claude/hooks/hooks.json) |

## 構成

```
agent-config/
├── .claude-plugin/marketplace.json  # マーケットプレイス agent-config(プラグインのソースはブランチ plugin)
├── claude/                    # プラグイン agent-config の中身(誰にでも寄与する部分)
│   ├── .claude-plugin/plugin.json
│   ├── rules/CLAUDE.md        # 全体の規約。フック load_global_rules.py が毎回読ませる
│   ├── rules/windows.md       # Windows の文字コード・改行・日本語の扱いの事実(Windows のときだけ読ませる)
│   ├── skills/<名前>/SKILL.md
│   ├── output-styles/agent-config.md  # プラグインを有効にすると使われる
│   └── hooks/                 # hooks.json が登録するフックのスクリプト
├── scripts/                   # lint・環境構築・プラグインのビルドのスクリプト。流し方はリポジトリ直下の CLAUDE.md
└── tests/                     # hooks と skill のテスト。流し方はリポジトリ直下の CLAUDE.md
```

## ほかのリポジトリで使う

```
claude plugin marketplace add small-chestnut/agent-config
claude plugin install agent-config@agent-config
```

- 入れるのはプラグインだけで、リポジトリに写すものは無い。プラグインは、main に push するたびに GitHub Actions がブランチ `plugin` に作り直す
- 入れると、全体の規約・skill・フック・output style `agent-config` が、どのリポジトリでも効く

## 規約の命題と原則

命題と階層の構成は、リポジトリ直下の CLAUDE.md の冒頭にある。開発の進め方の命題の面は、人間側の最適化と AI 側の最適化。安全は、最適化の制約条件。原則は、安全・人間側の最適化・AI 側の最適化の順に先にする。(ADR 0061-2)

なぜ(このリポジトリの命題): agent-config は、ほかのリポジトリで作業するときの拡張パーツで、そのリポジトリの規約と一緒に読み込まれる。ベストプラクティスから外れた文は、量によらず、ほかのリポジトリでの作業を誤らせる。無くても Claude ができる文は、その分だけ、ほかのリポジトリでの作業の負担になる。量を減らすこと自体を目指すと、あるべき文まで消す。
