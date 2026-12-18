# 0196-1 task-team を、VS Code の中の Claude Code のセッションで動かす

状態: 提案
日付: 2026-12-18
対象: 全体
決定者: 利用者

## 前提

1. Claude のデスクトップアプリの会話には、AI の書き換えが「ファイル名 +2 −2」のような要約でしか出ず、書き換えたコードを追えない。
2. AI を組み込んだエディタ(VS Code・Zed・Cursor・Devin Desktop・Google Antigravity・JetBrains)のどれも、2026-12-18 の公式の資料では、1つのアプリ・書き換えを追う・PL・SE・PG・QA のセッションどうしの連絡の全部を、そのままでは満たさない。
3. VS Code に組み込みのエージェントの Claude は、GitHub Copilot の契約か API キーで動き、Claude の Team 契約・個人の契約ではサインインできない(https://code.visualstudio.com/docs/agents/run/agent-harnesses)。
4. Claude Code 2.1.325 の CLI は、Windows で、`claude --bg --name <名前> "<文>"` で別のセッションを始め(`-w` で worktree も作る)、`SendMessage` で行きも帰りも届き、`claude attach <id>` で利用者が話しかけられ、`claude stop <id>` で止められる(この PC で 2026-12-18 に確かめた)。
5. VS Code の拡張機能 File Change Follower(`DamianEdwards.file-change-follower` 0.3.2)は、開いたフォルダの中で書き換えられたファイルを開き、変わった行へ飛んで色を付ける。開いたフォルダの外は見ない(https://marketplace.visualstudio.com/items?itemName=DamianEdwards.file-change-follower)。
6. 利用者が、VS Code の中で、前提4・5の形で試しの PG に話しかけ、書き換えを追えた(2026-12-18)。
7. Anthropic の VS Code の拡張機能 Claude Code(`anthropic.claude-code`)は、Claude の契約でサインインでき、会話の画面を持つが、別のセッションを自動で始める手段が資料に無い(https://code.claude.com/docs/en/vs-code-settings)。

## 決めたこと

task-team の PL・SE・PG・QA を、VS Code の中の Claude Code のセッションで動かし、書き換えは File Change Follower で追う。利用者が話す画面(ターミナルか拡張機能の会話の画面か)・デスクトップアプリの今の形を残すか・ADR 0103-1(worktree をアプリに作らせる)と 0071-2(`start_session` の effort)を置き換えるかは、この ADR では決めず、規則を書き換えるタスクで決める。

## 捨てた案

1. Claude のデスクトップアプリに留まる: 書き換えたコードを追えない(前提1)。
2. VS Code に組み込みのエージェント ウィンドウ: 今の Claude の契約が使えない(前提3)。
3. Zed: 外部のエージェントの書き換えを追えるが、エージェントが別のセッションを始める手段が無い。
4. Cursor・Devin Desktop・JetBrains: エージェントどうしの連絡が無い。
5. Google Antigravity: AI のチームの機能(/swarm)はエディタの無い画面だけで動き、Claude Code のフックを持ち込めない。
6. 書き換えを追う拡張機能を作る: 既にある File Change Follower で足りる(前提5・6)。

## 理由

1. 利用者しか知らない事情: AI に指示する画面とコードを見る画面が2つのアプリに分かれるのは面倒で、コードが変わっていく様を追えないと指示の精度が落ちると考えている。
2. 利用者しか知らない事情: 作り込んだ PL・SE・PG・QA のチームの仕組みは持っていきたく、今の Claude の Team 契約・個人の Ultra 契約が使えないのは嫌で、車輪の再発明はしたくない。
3. 前提4〜6で、この形は、契約を変えず、既にあるものだけで、1つのアプリの中で書き換えを追い、セッションを始めて連絡し合う土台になる。1つのタスクを終えられるかと、チームの一覧の表示は、規則を書き換えるタスクで確かめる。
