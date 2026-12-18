# 0196-multi-model VS Code で task-team を動かし、書き換えを追う

ステータス: 実装レビュー中
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 利用者が設計に進めると言う)
- [x] 2. VS Code で手で試す(完了条件: 利用者が、VS Code の中で、試しの PG に話しかけ、書き換えを追えたと言う)
- [x] 3. 設計を書く(完了条件: 設計の節と ADR を書き終える)
- [x] 4. 設計レビューを受ける(依存: 3)(完了条件: QA が設計を承認する)
- [x] 5. 分けたタスクのチケットを作る(依存: 4)(完了条件: 分けた2つのタスクの「未着手」のチケットがある)

## ゴール

task-team のマルチセッションの進め方を活かしたまま、VS Code の中で、AI がコードを書き換えていく様を追いながら、Claude のチームで開発できる土台が動くことを、利用者が手で確かめ、その決定を ADR に残す。

範囲外: task-team の規則を VS Code 用に書き換えること(分けたタスク)。Claude でない会社のモデルの使い分け(分けたタスク)。Claude の中の Sonnet・Opus・Fable の使い分け。

## 要件

### R1 コードを見る画面と AI に指示する画面を1つのアプリにする

- 要件: AI が書き換えるコードを見る画面と、AI に指示する画面は、1つのアプリの中にある。
- 決定者: 利用者
- なぜ: 2つのアプリに分かれていると面倒だから。
- 受け入れ条件 R1-1: 利用者が、アプリを切り替えずに、AI への指示と、AI が書き換えたコードの確認ができる。

### R2 AI の書き換えを、要約でなくコードそのもので追える

- 要件: AI がコードを書き換えている間、利用者は、コードが変わっていく様を、書き換えのたびに追える。1文字ずつ打たれる形でなくてよい。利用者が譲れないとした要件。
- 決定者: 利用者
- なぜ: 隣で AI が書き換えているように、コードが変わっていく様を追いたい(ペアプログラミングに近い)。「ファイル名 +80 −75」のような要約では、コードの変化をリアルタイムで見られず、追えていることにならないから。コードを目にしないと、指示の精度が落ちると利用者は考えている。
- 受け入れ条件 R2-1: AI がファイルを書き換えるたびに、利用者の画面のエディタに、そのファイルの変わった所のコードが、書き換えの直後に出る。「ファイル名 +2 −2」のような要約だけが出るものは、満たさない。

### R4 PL・SE・PG・QA のチームの仕組みを持っていく

- 要件: どのアプリにしても、task-team の PL・SE・PG・QA のチームの仕組み(役割ごとのセッション・セッションどうしの連絡・チームのまとまりの表示)を使い続けられる。
- 決定者: 利用者
- なぜ: せっかく作り込んだ仕組みだから。デスクトップアプリで R1〜R3 ができるなら留まり、できないなら移る。
- 受け入れ条件 R4-1: 選んだアプリで、PL が SE・PG・QA のセッションを開始し、セッションどうしでメッセージを送り合って、1つのタスクを終えられる。

### R5 VS Code を土台にし、足りない所は既にある拡張機能で済ませる

- 要件: 開発環境は、`0196-multi-model/vscode-env.svg` の形(VS Code の中に、左に役割のセッションの一覧、真ん中に AI が書き換えるコード、右に PL との会話)にする。足りない所は、なるべく既にある拡張機能で済ませ、作るのは既にあるもので済まない所だけにする。
- 決定者: 利用者
- なぜ: 車輪の再発明をしたくないから。
- 受け入れ条件 R5-1: 設計の、作って足す部分のそれぞれに、既にある拡張機能・VS Code の設定で済まない理由が書いてある。

### R6 今持っている契約で使う

- 要件: モデルは、今持っている Claude の契約(今の Team 契約と、個人で持っている Ultra 契約)で使い、VS Code のために GitHub Copilot の契約や API キーを足さない。
- 決定者: 利用者
- なぜ: 今の契約が使えないのは嫌だから。
- 受け入れ条件 R6-1: VS Code の中の Claude のセッションが、今の Claude の Team 契約か個人の Ultra 契約でサインインして動く。

### 分けたタスク

#### task-team の規則を VS Code 用に書き換える

ゴール: PL・SE・PG・QA の規則とフックを、VS Code の中の Claude Code の CLI のセッション(ADR 0196-1)で動く形に書き換える。

なぜ分けたか: このタスクのコンテキストが大きくなり、書き換えの設計まで続けると自動の圧縮を超える見込みだから。利用者が最初に確かめる「土台が動くか」は、このタスクで確かめた。

- 要件: このタスクの R1・R2・R4・R5・R6 を引き継ぐ(なぜも同じ)。受け入れ条件: VS Code の中で、PL が `claude --bg` で SE・PG・QA を始め、セッションどうしの `SendMessage` で1つのタスクを終え、利用者が File Change Follower で書き換えを追える。
- 置き換える所: `start_session`・`set_session_title`・`list_sessions`・`archive_session`・`get_session`・`set_pinned`・分割表示を使う規則(task-team-lead・task-team-se の SKILL.md)と、それを前提にするフック(remind_pin_after_starting_se.py・remind_stop_tasks_after_archive_refused.py・block_new_branch_worktree.py の文)とその仕様・テスト。
- ADR 0103-1(worktree をアプリに作らせる)と 0071-2(`start_session` の effort)を、新しい ADR で置き換えるかを、このタスクで決める。
- 要件(両方で使える): 規則を書き換えた後も、デスクトップアプリと VS Code の両方で task-team を使える。ただし、そのために規則が読み込むコンテキストを肥大化させすぎない。増える量が多すぎなければ、常に両方を書いておいてよい。決定者: 利用者。なぜ: 両方使えたほうが良いが、コンテキストが肥大化しすぎるのは怖いから。
- 決まっていない問い:利用者が話す画面を、VS Code のターミナル(`claude attach`)にするか、Claude Code の拡張機能の会話の画面にできるか。PG の worktree を File Change Follower が見るフォルダにどう入れるか。

#### Claude とほかの会社のモデルを使い分ける

ゴール: VS Code の中の task-team で、役割のセッションを、Claude とほかの会社のモデルで使い分けられるようにする。

なぜ分けたか: 利用者が、マルチモデルはほかの要件より優先度が少し下だと言ったから。先に、VS Code の中で Claude のチームが動き、書き換えを追えることを確かめる。

##### R3 Claude と、ほかの会社のモデルを使い分けられる

- 要件: task-team のマルチセッションの進め方を活かしたまま、その場に応じて、会社の違うモデルに替えたり使い分けたりできる。Claude は必ず使え、ほかの会社(GPT・Gemini など)はどれでもよい。Claude の中の Sonnet・Opus・Fable の使い分けは、この要件に入らない。
- 決定者: 利用者
- なぜ: 今の task-team のマルチセッションの進め方は良い形なので、活かしたまま、ほかのモデルにも広げてみたいから。
- 受け入れ条件 R3-1: task-team の役割のセッションを、Claude のモデルでも、Claude でない会社のモデルでも動かせる。
- 契約: Claude でない会社のモデルは、まず無料のアカウントで使う(決定者: 利用者。なぜ: 一旦無料でよいと利用者が言ったから)。


### 決まっていない問い

- なし

## 設計

### ADR

- `docs/adr/0196-1-task-team-on-vscode.md`(提案): task-team を、VS Code の中の Claude Code の CLI のセッションで動かし、書き換えは File Change Follower で追う。(R1・R2・R4・R5・R6)

### 置くファイルと名前・データ

- `docs/adr/0196-1-task-team-on-vscode.md`(R1・R2・R4・R5・R6)
- リポジトリのほかのファイルは変えない。試しは SE の scratchpad のフォルダで、利用者の PC の VS Code に拡張機能 `anthropic.claude-code` と `DamianEdwards.file-change-follower` を入れて行った(利用者が入れてよいと言った)。

### 手順

1. 試し(SE が利用者と行い、済んだ): scratchpad に `src/button.css`・`src/price.js` と `.vscode/settings.json`(`fileChangeFollower.enabled: true`)を置いて `code` で開き、`claude --bg --name "試し PG"` で試しの PG を始めて6回ずつ書き換えさせ、利用者が `claude attach <id>` で話しかけた。結果: 利用者が「追えた」と言った(R1-1・R2-1・R6-1。ログに「Claude Ultra」と出た)。`SendMessage` は行きも帰りも届いた(R4-1 の連絡の所)。
2. 確かめ方: ADR 0196-1 の前提4〜6が、手順1の結果と合っているかを読む。
3. このタスクで満たすのは、R1-1・R2-1・R6-1 と、R4 のうちセッションを始めて `SendMessage` で行き帰り連絡する所まで。R4-1(1つのタスクを終える・チームのまとまりの表示)と R5-1(`vscode-env.svg` の形・作って足す部分の理由)は、分けたタスク「task-team の規則を VS Code 用に書き換える」で満たす。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| なし(コードを変えない) | - | - |

### サブタスクの前提

出典: https://code.visualstudio.com/docs/agents/run/agent-harnesses ・ https://code.visualstudio.com/docs/agents/run/tools ・ https://code.claude.com/docs/en/cross-session-messaging ・ https://code.claude.com/docs/en/agent-view ・ https://marketplace.visualstudio.com/items?itemName=DamianEdwards.file-change-follower ・ チームの共有ノートの 0196-apps-research.md

## 実装

- 分けたタスクのチケット: `docs/tasks/0197-vscode-task-team.md`(モックアップを `0197-vscode-task-team/vscode-env.svg` へ写した。利用者が、話す画面はターミナルでなくモックアップの右の会話の画面だと言ったので、要件に足した)・`docs/tasks/0198-multi-vendor-models.md`。どちらも既定のブランチに push 済み。

## レビュー

- [x] 要件 R4(受け入れ条件 R4-1「1つのタスクを終えられる」と「チームのまとまりの表示」)と R5(`vscode-env.svg` の形: 左に役割のセッションの一覧・右に PL との会話)を果たす設計の行が無い。手順1で確かめたのは `SendMessage` の行き帰りだけで、ADR 0196-1 の理由3は満たすと書いている。このタスクで確かめるか、分けたタスクの要件へ移すかを、設計か要件に書く。
- [x] ADR 0196-1 の「決めたこと」が「利用者は VS Code のターミナルで話す」「task-team を CLI のセッションで動かす」と決めているが、分けたタスクの「決まっていない問い」は、話す画面を拡張機能の会話の画面にできるか、デスクトップアプリの今の形も残すかを開いたままにしていて、食い違う。入れた拡張機能 `anthropic.claude-code` の会話の画面は「捨てた案」にも無い。
- [x] ADR 0196-1 が採用になると、採用の ADR 0103-1(worktree は `start_session` の `use_worktree` でアプリに作らせ、`git worktree add` をフックで止める)・0071-2(`start_session` の effort)と食い違うが、それらを 0196-1 で置き換えるのか、分けたタスクで置き換えるのかが書かれていない。
- [x] Nit: 「#### R3」が分けたタスクの見出しと同じ深さにあり、3つ目の分けたタスクに読める。
