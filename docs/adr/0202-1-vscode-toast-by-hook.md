# 0202-1 VS Code では、利用者を待つセッションを、プラグインのフックが出す Windows の通知で知らせる

状態: 採用
日付: 2026-12-18
対象: notify_user_in_vscode.py
決定者: 利用者

## 前提

1. デスクトップアプリは、アプリが前面にないとき、ツールの許可を求めたとき・選択肢で質問したとき・セッションが返答を終えて利用者を待つときに、Windows の通知(バナーと音)を出し、押すとその会話を開く(この PC のデスクトップアプリの通知の設定。2026-12-18 に読んだ)。
2. VS Code の拡張機能 Claude Code には、OS の通知を出す設定が無く、会話のタブの点の色(許可を待つと青・隠れたタブで返答を終えるとオレンジ)だけで知らせる。CLI の `preferredNotifChannel` にも Windows の通知を出す値が無い(https://code.claude.com/docs/en/vs-code-guide ・https://code.claude.com/docs/en/vs-code-settings ・https://code.claude.com/docs/en/terminal-config 。2026-12-18 に読んだ)。
3. フックの `Notification` は許可を約6秒待つと `notification_type: permission_prompt` で、`Stop` は返答を終えると動く。選択肢の質問(`AskUserQuestion`)で動く `Notification` は資料に無いが、`PreToolUse` はそのツールで動く(https://code.claude.com/docs/en/hooks 。2026-12-18 に読んだ)。
4. 環境変数 `CLAUDE_CODE_ENTRYPOINT` は、デスクトップアプリのセッションで `claude-desktop`、VS Code の会話の画面で `claude-vscode`、`claude --bg` のセッションで `cli` になる(この PC の会話の記録で 2026-12-18 に確かめた)。
5. Windows PowerShell 5.1 は、モジュールを入れずに、Windows に入っている WinRT の `ToastNotificationManager` で Windows の通知を出せる(この PC で 2026-12-18 に試した)。
6. VS Code では、PL がバックグラウンドのセッションを `--permission-mode auto` で始め、そのセッションが利用者を待つときは PL に知らせ、PL がそれを止めて会話の画面にタブを開く。動いているバックグラウンドのセッションには、会話の画面から送れない(ADR 0197-1)。

## 決めたこと

VS Code の会話の画面のセッションで、デスクトップアプリが Windows の通知を出す3つの場面に、agent-config のプラグインのフックが、Windows の通知を出す。

## 捨てた案

1. VS Code の中の通知(`showInformationMessage`)をチームの一覧の拡張機能で出す: VS Code を見ていないときに気づけない(0202-vscode-notify の R1-2)。
2. 公式の資料の例の、PowerShell の MessageBox を出す: 押すまで消えないダイアログで、デスクトップアプリの通知と違う形になる。
3. Windows の通知を出すモジュール(BurntToast など)を入れる: Windows に入っている仕組みで足り(前提5)、利用者の PC ごとに入れる手間が増える。
4. デスクトップアプリのセッションでもフックが通知を出す: デスクトップアプリの通知と二重になる(前提1)。
5. バックグラウンドのセッションでも通知を出す: 利用者は通知から許可も回答もできず、利用者を待つことは PL が会話のタブを開いて知らせる(前提6)。

## 理由

1. 利用者しか知らない事情: PL などが利用者を呼んでいるなら、離席中やほかの作業中でも知らせてくれないと困る。VS Code に移る狙いは、話す仕組みの使い勝手を落とさずに、コードも追えるようにすることで、使い勝手が落ちるのは駄目。
2. 利用者しか知らない事情: 知らせ方は、独自の仕組みを作らず、Claude Code の仕組みと同じにしたい。
3. VS Code の拡張機能と CLI には Windows の通知を出す手段が無い(前提2)ので、Claude Code の仕組みのうち、利用者が動きを足すためのフック(前提3)で、デスクトップアプリと同じ場面に足す。
4. 利用者が、デスクトップアプリと同じ3つの場面で Windows の通知を出す形で、設計に進めると答えた。
