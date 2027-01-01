# 0215-allow-sessionless-worktree セッションを開かない作業フォルダ(worktree)を作るときは、フックで止めない

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 利用者が設計に進めると言う)
- [x] 2. 設計を書く(完了条件: QA が設計を承認する)
- [x] 3. worktree を作っても止まらず、git で作った worktree でセッションを開こうとすると止まる(依存: 2)(完了条件: テスト一覧のテストと、手順4の確かめが通る)
- [ ] 4. 使っている Claude Code に入る(依存: 3)(完了条件: main にマージし、プラグインを更新した)

## ゴール

Claude が、セッションを開かない worktree を git で作るときは、フックで止められない。

範囲外: 信頼の確認そのものを切る・緩めること。

## 要件

### R1 セッションを開かない worktree は止めない

- 要件: Claude が、セッションを開かない worktree を `git worktree add` で作るとき、新しいブランチを作る形でも止めない。
- 決定者: Claude(利用者は、この形で直すタスクを始めることに同意した)
- なぜ: 止める理由(git で作った worktree で最初にセッションを開くと、利用者が信頼を聞かれる)は、セッションを開かない worktree には当てはまらない。会話の記録では、2026-11-27 から 2027-01-01 までに止まった32回のうち、セッションを開くためと読めたのは4回で、最後は 2026-12-08。ほかは、再現・確認・マージ・別のブランチでの修正のための worktree だった。
- 受け入れ条件 R1-1: `git worktree add -b <ブランチ> <フォルダ> <コミット>` が、フックで止まらずに走る。

### R2 git で作った worktree でセッションを開くのは、開くときに止める

- 要件: Claude が、git で作った worktree を `cwd` にして `start_session` でセッションを開こうとしたら、止めて、アプリに worktree を作らせるよう返す。アプリが作った worktree では止めない。
- 決定者: Claude(利用者は、この形で設計に進めることに同意した)
- なぜ: 利用者が信頼を聞かれるのは、git で作った worktree でセッションを開くときだけ。フックを消すだけだと、PL が同じ間違いをしたときに、また聞かれる。
- 受け入れ条件 R2-1: 信頼の記録の無い git の worktree を `cwd` に `start_session` を使うと、`use_worktree` の値に関わらず、セッションは開始されず、アプリに作らせるよう返る。
- 受け入れ条件 R2-2: アプリが作った worktree(信頼の記録が `true`)か、リポジトリ本体のフォルダを `cwd` にした `start_session` は、止まらない。

### 分けたタスク

### 決まっていない問い

## 設計

### ADR

- 0215-1(提案): 止める場所を、worktree を作る時から、セッションを開始する時に移す。0103-1 を置き換える。

### 置くファイルと名前・データ

- `claude/hooks/block_session_in_git_worktree.py`(新規。R2): 振る舞いは仕様 `docs/specs/block_session_in_git_worktree.py.md` のとおり。入力は `hook_event.py` の `read_event` で読む。止めるときは、下の文を UTF-8 で標準エラーに書いて exit 2、ほかは何も出さずに exit 0。docstring に「(ADR 0215-1)」を書く。
- 止めたときに返す文(AI が読む文。一字一句このまま入れ、途中で改行しない):

  ```text
  git で作った worktree でセッションを開くのを止めました。ここで開くと、このフォルダを信頼するかを、利用者が聞かれます。新しいタスクの worktree は、cwd を渡さないか、リポジトリ本体のフォルダを cwd にして、start_session の use_worktree: true でアプリに作らせ、アプリがほかのタスクのフォルダを使い回しても、そのまま使ってください。アプリが作った worktree なのに止まったら、止まったことと、このフォルダのパスを、利用者に伝えてください。
  ```
- `claude/hooks/hooks.json`(R1・R2): `PreToolUse` から `block_new_branch_worktree.py` の項目(matcher `Bash|PowerShell`)を消し、matcher `mcp__ccd_session__start_session` で新しいフックを呼ぶ項目を足す。コマンドの書き方は隣の項目と同じ。
- `claude/hooks/block_new_branch_worktree.py` と `tests/test_block_new_branch_worktree.py` を消す(R1)。`git_command_args.py` は、ほかの2つのフックが使うので残す。
- `README.md` の「新しいタスクの作業フォルダ(git worktree)を、コマンドでなくアプリに作らせる」の行(R2): 左の欄を「新しいタスクの会話を、git のコマンドで作った作業フォルダ(git worktree)で開こうとしたら止めて、アプリに作らせる(フォルダを信頼するかを、利用者が聞かれないようにする)」に、リンクを新しいフックに変える。

### 手順

1. テスト一覧のテストを先に書き、失敗するのを見てから、フックを書く(R2)。
2. 古いフックとテストを消し、`hooks.json` と `README.md` を直す(R1・R2)。
3. `python scripts/lint.py` と、変えた所のテストと、`tests/medium_test_plugin_layout.py`・`tests/medium_test_readme_feature_list.py`・`tests/medium_test_build_plugin.py` を通す。
4. Claude Code の中で、フックが動くことを1回確かめる(R1-1・R2-1・R2-2)。テストには残さない。
   1. スクラッチパッドに、名前が `ccd_session` で、ツール `start_session`(引数 `cwd`・`use_worktree`)が「開始した」とだけ返す、標準入出力の MCP サーバーの代わりを書く。本物の `start_session` は使わない(止まらなかったときに、利用者が信頼を聞かれるため)。
   2. `python scripts/build_plugin.py <出力先>` の後に、`claude -p --plugin-dir <出力先>/plugin --mcp-config <代わりのサーバーの設定> --strict-mcp-config --model haiku --allowedTools "mcp__ccd_session__start_session,Bash(git worktree add *),PowerShell(git worktree add *)"` で、スクラッチパッドに作った試し用のリポジトリから、`git worktree add -b try <フォルダ>` をさせ、次に、そのフォルダを `cwd` に `use_worktree: false` で `start_session` を使わせ、最後に、このリポジトリのこの worktree を `cwd` に同じことをさせる。
   3. worktree が作られ、1つ目の `start_session` は上の文で止まり、2つ目は「開始した」と返れば、よい。入れてあるプラグインの古いフックも動いて `git worktree add` が止まるなら、worktree は先に自分で `git worktree add <フォルダ> <既にあるブランチ>` で作り、R1-1 は、`hooks.json` に古いフックが無いことで確かめる。
   4. 試し用のリポジトリは、スクラッチパッドに残してよい。

### テスト一覧

テストのファイルは `tests/medium_test_block_session_in_git_worktree.py`。フックの `main` を `helpers.run_main` で呼び、一時フォルダに置いた `.claude.json` を `CLAUDE_CONFIG_DIR` で読ませる。worktree は、`.git` のファイルを書いて作り、git は走らせない。

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| 信頼の記録の無い git の worktree(とその中のフォルダ・`~/` で始まるパスで渡したもの)でセッションを開始しようとすると、`use_worktree` が true でも false でも無くても止めて、アプリに作らせるよう返す | medium | R2-1 |
| 信頼の記録が true の worktree では止めない(区切りが `/` の記録と `\` の `cwd`・中のフォルダを `cwd` にしたときも) | medium | R2-2 |
| リポジトリ本体・サブモジュール・git の外のフォルダでは止めない | medium | R2-2 |
| `cwd` が無い・`host` がある・`target` が cloud のときは止めない | medium | R2-2 |
| `.claude.json` が無いか、JSON として読めないか、`projects` が無ければ止めない | medium | R2-2 |
| 消す: `tests/test_block_new_branch_worktree.py` の全部(4つ) | - | R1-1 |

### サブタスクの前提

## 実装

- テストと lint: `tests/medium_test_block_session_in_git_worktree.py` は、フックを書く前に失敗し、書いた後に通った。`medium_test_plugin_layout.py`・`medium_test_readme_feature_list.py`・`medium_test_build_plugin.py` と合わせて20件が通り、`python scripts/lint.py` も通った。small と medium の全部は、手元では実行していない(push 後の CI で実行される)。
- 手順4の確かめ(Claude Code 2.1.354、`start_session` は代わりの MCP サーバー):
  - R1-1: `git worktree add -b try <フォルダ>` は止まらず、worktree ができた。
  - R2-1: その worktree を `cwd` に `use_worktree: false` で `start_session` を使うと、設計の文で止まった。
  - R2-2: アプリが作ったこの worktree を `cwd` にすると、「開始した」と返った。

## レビュー

- [x] 設計(R2、止めたときに返す文・仕様の「`use_worktree` が `true` のとき…止めない」): 返す文は `use_worktree: true` にするとだけ言い、`cwd` をどうするかを言わないので、読んだ Claude は、`cwd` を git の worktree のままにして `true` にするとも、`cwd` を外すか本体のフォルダにするとも読める。前者で呼び直すとフックは通すが、信頼の記録の無いフォルダを `cwd` に渡して `true` にしたときに利用者が信頼を聞かれないことは、ADR 0215-1 の前提に無い(前提が調べたのは `use_worktree: false` だけ)。聞かれるなら、R2 の「なぜ」を果たさない。
- [x] 設計(R2、仕様の `cwd` の読み方): `start_session` の `cwd` は、絶対パスのほかに `~/` で始まるパスも受け取る(`start_session` の引数の説明)。仕様に `~` をホームのフォルダに展開することが無く、`~/` で渡した git の worktree は `.git` が見つからずに、止まらない。
- [x] Nit: 手順4の2: `--allowedTools` が `Bash(git worktree add *)` だけなので、Windows で Claude が PowerShell ツールを選ぶと、フックでなく許可の確認で `git worktree add` が走らず、R1-1 を確かめられない。
- 実装(98c2221): 直さないと承認できない指摘なし
