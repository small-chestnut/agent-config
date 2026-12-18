# 0202-vscode-notify VS Code でも、利用者を呼んでいるセッションを知らせる

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 利用者が、知らせ方を決めて、設計に進めると言う)
- [x] 2. 通知を出すフックを作る(依存: 1)(完了条件: テスト一覧の small のテストと lint が通る)
- [x] 3. 通知の出方と押したときの動きを確かめる(依存: 2)(完了条件: 利用者が、手順7のマージの前の確かめで、3つの本文の通知が出て、押すとその会話のタブが開き、VS Code が前面のときとデスクトップアプリのときは出ないと確かめる)
- [ ] 4. VS Code で3つの場面の通知を確かめる(依存: 3)(完了条件: マージの後のインストールの後に、利用者が、VS Code の会話の画面で3つの場面に通知が出て、デスクトップアプリでは通知が二重にならないと確かめる)

## ゴール

VS Code で動かしていても、デスクトップアプリと同じように、PL などのセッションが利用者を呼んでいたら利用者に知らせる。

範囲外: 「チーム」の一覧で、どれが動いていてどれが待っているかを一目で分かるようにすること(0201-follow-chosen-team の R17)。

## 要件

0201-follow-chosen-team の R16 から分けたタスク。0197-vscode-task-team の R11(デスクトップアプリより使い勝手を落とさない)から抜けていた所。

### R1 利用者を呼んでいるセッションを知らせる

- 要件: VS Code で動かしていても、PL などのセッションが利用者を呼んでいる(利用者を待つ)ときは、デスクトップアプリと同じように、利用者に知らせる。知らせ方は、独自の仕組みを作らず、Claude Code の仕組みと同じにする。
- 決定者: 利用者
- なぜ: 今のデスクトップアプリと同じように、PL などが利用者を呼んでいるなら知らせてくれないと、離席中やほかの作業中に気づけず困るから。Claude に当然ある機能なので、考慮済みだと思っていた(利用者、2026-12-18)。
- 受け入れ条件 R1-1: VS Code で、セッションが利用者を待つと、利用者が会話を開かずにそれに気づける。
- 受け入れ条件 R1-2: VS Code を見ていないとき(離席中・ほかのアプリで作業中)でも、利用者を待つセッションがあると気づける。
- 受け入れ条件 R1-3: デスクトップアプリで Windows の通知が出る3つの場面(ツールを使う許可を求めたとき・選択肢を出して質問したとき・セッションがターンを終えて利用者を待つとき)のどれでも、VS Code でも Windows の通知が出る。利用者が、この3つの場面で通知を出す形で設計に進めると答えた(2026-12-18)。

### R2 デスクトップアプリで話す仕組みの使い勝手を落とさない

- 要件: VS Code に移ってコードを追えるようにするのは、デスクトップアプリでセッションと話す仕組みの使い勝手に足すものであり、その使い勝手は1つも落とさない(デグレさせない)。
- 決定者: 利用者
- なぜ: VS Code に移る狙いは、今のように話す仕組みの使い勝手を落とさずに、コードも追えるようにすることで、追加したのはコードを追える所だけだから。前者がデグレするのは、システム開発として駄目(利用者、2026-12-18)。
- 受け入れ条件 R2-1: デスクトップアプリで、利用者が、利用者を待つセッションに気づけた場面のどれでも、VS Code でも気づける。

### R3 デスクトップアプリの通知との2つの違いは、このままにする

- 要件: (1) バックグラウンドのセッションには通知せず、利用者を待つことは PL が会話のタブを開いて知らせる。(2) VS Code の通知は、いつもバナーと音で出し、場面ごとに止めたり音を消したりする設定は持たない。この2つは、デスクトップアプリと違うが、このままにする。
- 決定者: 利用者
- なぜ: このままでよく、不満があれば後で調整する(利用者、2026-12-18)。
- 受け入れ条件 R3-1: バックグラウンドのセッションでは通知が出ず、通知の設定は無い。

### 分けたタスク

### 決まっていない問い


## 設計

### ADR

- 0202-1(採用): VS Code では、利用者を待つセッションを、プラグインのフックが出す Windows の通知で知らせる。
- 見落としの確かめに読んだもの: 0196-1・0197-1・0200-1(VS Code でチームを動かす形)・0142-2(フックの例外の捕まえ方)。ぶつかる所は無い。

調べたこと(2026-12-18):

1. デスクトップアプリの通知の設定は、許可を求めたとき・質問したとき・返答を終えたときに、アプリが前面でなければバナーと音(この PC の設定を読んだ)。
2. VS Code の拡張機能 Claude Code に OS の通知の設定は無く、会話のタブの点の色だけで知らせる。`preferredNotifChannel` にも Windows の通知の値は無い(https://code.claude.com/docs/en/vs-code-guide ・https://code.claude.com/docs/en/vs-code-settings ・https://code.claude.com/docs/en/terminal-config )。
3. `Notification` の `permission_prompt` は許可を約6秒待つと動く。`Stop` の入力には `background_tasks` があり、バックグラウンドの作業を待って止まったかが分かる。`AskUserQuestion` で動く `Notification` は資料に無く、`PreToolUse` はそのツールで動く(https://code.claude.com/docs/en/hooks )。
4. `CLAUDE_CODE_ENTRYPOINT` は、デスクトップアプリで `claude-desktop`、VS Code の会話の画面で `claude-vscode`、`claude --bg` で `cli`(この PC の会話の記録)。フックは VS Code の会話の画面のセッションでも動いている(同じ記録に SessionStart のフックの結果がある)。
5. 下の「通知を出す PowerShell」は、この PC の Windows PowerShell 5.1 でエラー無く動いた。

### 置くファイルと名前・データ

- `claude/hooks/notify_user_in_vscode.py`(新しく作る)(R1・R2): 振る舞いは仕様 `docs/specs/notify_user_in_vscode.py.md` のとおり。仕様はこの設計のコミットで書いた。
- `claude/hooks/hooks.json`(R1-3): 次の3つを足す。コマンドはほかのフックと同じ形(`P=python3; python3 -c '' 2>/dev/null || P=python; "$P" "${CLAUDE_PLUGIN_ROOT}/hooks/notify_user_in_vscode.py"`)。
  - `"Notification"` のキーを足し、`"matcher": "permission_prompt"` の要素にする。
  - `"PreToolUse"` の配列の末尾に、`"matcher": "AskUserQuestion"` の要素を足す。
  - `"Stop"` のキーを足し、matcher の無い要素にする。
- `tests/test_notify_user_in_vscode.py`(新しく作る): テスト一覧のテスト。
- `README.md`(R1): 「1つのタスクを、AI の開発チームで進める(task-team)」の表の末尾(今の70行目の次)に、`| VS Code の中のセッションが利用者を待つと、Windows の通知で知らせる | [notify_user_in_vscode.py](claude/hooks/notify_user_in_vscode.py) |` を足す。0201-follow-chosen-team が同じ表の63行目を直しているので、63行目の近くには足さない。

### 手順

1. フックの形は、`claude/hooks/remind_pin_after_starting_se.py`(全体)とそのテスト `tests/test_remind_pin_after_starting_se.py`(全体)に合わせ、入力は `hook_event.read_event` で読む。通知を出すかと本文を決める所は、入力の dict と `CLAUDE_CODE_ENTRYPOINT` の値と「前面が VS Code か」を引数に取る関数にし、OS に触らずに small で試せるようにする(R1-3・R2-1)。
2. 前面のウィンドウが VS Code かは、`ctypes` で `user32.GetForegroundWindow`・`GetWindowThreadProcessId`・`kernel32.OpenProcess`(`PROCESS_QUERY_LIMITED_INFORMATION`)・`QueryFullProcessImageNameW` を呼び、実行ファイルの名前が `Code.exe`(大文字小文字を区別しない)かで決める。
3. 通知は、`powershell.exe -NoProfile -NonInteractive -EncodedCommand <UTF-16LE の base64>` を、`creationflags=subprocess.CREATE_NO_WINDOW` の `subprocess.Popen` で出し、終わりを待たない。見出しと本文は `xml.sax.saxutils.escape` で XML の文字を逃がしてから、PowerShell の単一引用符の文字列に入れる(`'` は `''` にする)。
4. 例外は、ADR 0142-2 のとおり、起きる例外が分かる所では絞り、通知を出す所(手順2・3)は全部の例外を捕まえて `logging.exception` で標準エラーに書き、終了コード 0 で終わる。
5. 通知を出す PowerShell(`<見出し>`・`<本文>`・`<session_id>` を入れる。AppUserModelID は VS Code の `Microsoft.VisualStudioCode` にし、通知の送り元を「Visual Studio Code」にする。デスクトップアプリの通知の送り元がそのアプリであるのと揃えるため。R2-1):

```powershell
$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]
$null = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]
$xml = New-Object Windows.Data.Xml.Dom.XmlDocument
$xml.LoadXml('<toast activationType="protocol" launch="vscode://anthropic.claude-code/open?session=<session_id>"><visual><binding template="ToastGeneric"><text><見出し></text><text><本文></text></binding></visual></toast>')
$app = 'Microsoft.VisualStudioCode'
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
```

6. バックグラウンドのセッション(`cli`)には通知を出さない。PL が `--permission-mode auto` で始めるので許可を求めて止まらず、利用者を待つときは PL に知らせ、PL がタブを開いて返答を終えたときの通知で気づける(`claude/skills/task-team-lead/vscode.md` の6行目・9行目。ADR 0197-1)。前面が VS Code のときに止めるのは、会話のタブを持つ `claude-vscode` のセッションだけになる(R1-1・R2-1)。
7. 実装の確かめは2回に分ける(R1-1・R1-2・R1-3・R2-1)。VS Code の会話の画面にローカルのプラグインを読ませる方法が資料に無いので、フックを登録した所までの確かめは、マージの後のインストールの後にする。フックは終了コード 0 で終わり、Claude の動きを止めないので、既定のブランチに入れても壊すものは無い。
   - マージの前(サブタスク3): PG が、`CLAUDE_CODE_ENTRYPOINT=claude-vscode` を付けて、フックのスクリプトを、3つの場面の入力の JSON(`session_id` には、この PC の会話の記録のうち `entrypoint` が `claude-vscode` のセッションの id を入れる)を標準入力に渡して直に動かす。VS Code をほかのウィンドウの後ろにした状態で3つの本文の通知が出て、押すとそのセッションの会話のタブが VS Code に開くこと、VS Code を前面にすると出ないこと、`CLAUDE_CODE_ENTRYPOINT=claude-desktop` では出ないことを、利用者に見てもらう。
   - マージの後(サブタスク4): SE がマージの後のインストールをした後に、VS Code の会話の画面のセッションで、VS Code をほかのウィンドウの後ろにした状態で、(a) 許可の要るコマンドを頼む (b) 選択肢で質問させる (c) 返答を終えさせる、の3つで通知が出て、押すとその会話のタブが開くかと、デスクトップアプリのセッションで返答を終えても通知が二重にならないかを、利用者に見てもらう。直す所が出たら、直すタスクを新しく起こす。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| test_VS_Codeの会話の画面で許可を求めたら許可を待つ本文を返す | small | R1-3 |
| test_バックグラウンドのセッションでは許可を求めても質問しても通知しない | small | R1-1・R3-1 |
| test_選択肢で質問したら回答を待つ本文を返す | small | R1-3 |
| test_VS_Codeの会話の画面で返答を終えたら入力を待つ本文を返す | small | R1-3 |
| test_バックグラウンドのセッションが返答を終えても通知しない | small | R1 |
| test_CLAUDE_CODE_ENTRYPOINTが無いかほかの値なら通知しない | small | R1 |
| test_バックグラウンドの作業を待って止まったときは通知しない | small | R1 |
| test_デスクトップアプリのセッションでは通知しない | small | R2-1 |
| test_前面がVS_Codeなら通知しない | small | R2-1 |
| test_許可を求めるほかのNotificationでは通知しない | small | R1-3 |
| test_通知のXMLは見出しと本文を逃がし押すとそのセッションの会話を開く | small | R1-1 |

### サブタスクの前提

### 設計への問い

- 手順7は、`build_plugin.py` で作ったプラグインを VS Code の会話の画面のセッションに読ませる前提だが、VS Code の拡張機能の公式の資料(https://code.claude.com/docs/en/vs-code 、vs-code-guide 、plugins。2026-12-18 に読んだ)には、ローカルのフォルダのプラグインを読ませる方法(`--plugin-dir` に当たるもの)が無い。VS Code の会話の画面は、`/plugins` でマーケットプレイスから入れる方法と、ユーザースコープで入れたものが端末・デスクトップアプリ・VS Code で共通になる、とだけ書いてある。端末で `claude --plugin-dir` を使うと `CLAUDE_CODE_ENTRYPOINT` が `cli` になり、このフックは通知を出さないので、確かめにならない。
- 確かめる前に、読ませ方を決めてほしい。案: 既定のブランチにマージして、マージの後のインストール(`claude plugin update`)をしてから、利用者に VS Code で確かめてもらう(確かめて直すべき点が出たら、直す作業を新しく起こす)。
- 直した所: 手順7を、マージの前に PG がフックを直に動かして通知の出方と押したときの動きを確かめる所(サブタスク3)と、マージの後のインストールの後に VS Code の会話の画面で3つの場面を確かめる所(サブタスク4)に分けた。
- 2回目の問い(サブタスク3の確認中に、利用者が指摘): 通知の送り元の名前が「Windows PowerShell」と出る。設計の手順5が、PowerShell の AppUserModelID を使うと決めているため。利用者は「VS Code は PowerShell ではない」と言い、VS Code の通知なのに送り元が PowerShell なのを望まない。この PC では、VS Code は AppUserModelID `Microsoft.VisualStudioCode` で登録されている(`Get-StartApps`)。これを使えば、送り元が「Visual Studio Code」になると考えられる(PG が試しに1つ出して、利用者に見てもらっている最中)。AppUserModelID を決め直してほしい。

- 2回目の問いで直した所: 手順5の AppUserModelID を、VS Code の `Microsoft.VisualStudioCode` にした。
## 実装

- `claude/hooks/notify_user_in_vscode.py` を作り、`claude/hooks/hooks.json` に `Notification`(`permission_prompt`)・`PreToolUse`(`AskUserQuestion`)・`Stop` の3つを足し、`README.md` の機能の一覧に1行足した。
- テスト一覧の11個は `tests/test_notify_user_in_vscode.py`(small)にある。通知を出すかと本文は `toast_text(event, entrypoint, foreground_is_vscode)`、通知の XML は `toast_xml`・PowerShell は `toast_script` で、どれも OS に触らない。
- 2回目の問いを受けて、通知の AppUserModelID を `Microsoft.VisualStudioCode` に直した(通知の送り元が「Visual Studio Code」になる)。直した後も、small・medium の全部と lint は通った。
- 実行したもの: `python -m unittest discover -s tests -p "*test_*.py"`(224 件すべて成功)・`python scripts/lint.py`(ruff・重複の検査とも指摘なし)。
- 動かして確かめたもの(テストにしない): `toast_script` の出力を PowerShell の構文の解析に通して、エラー 0 件。`CLAUDE_CODE_ENTRYPOINT=claude-desktop` で `main` を別のプロセスで動かして、標準出力・標準エラーが空で終了コード 0。`foreground_is_vscode()` はこの会話の画面が前面のとき False を返した。
- まだ確かめていないもの(サブタスク3で利用者に見てもらう): 前面が VS Code のときに `foreground_is_vscode()` が True になること、実際に Windows の通知が出て押すと会話のタブが開くこと。
- サブタスク3の確かめの結果(2026-12-18。`CLAUDE_CODE_ENTRYPOINT=claude-vscode` を付けてフックを直に動かし、`session_id` にはこの PC の VS Code の会話の記録のセッションの id を入れた。利用者が見た):
  - VS Code を後ろにして、通知の送り元を VS Code の AppUserModelID にした通知が出て、送り元が「Visual Studio Code」と出た(最初は PowerShell の ID で、利用者の指摘で直した)。
  - 3つの場面の通知が出て、通知センターに3つの本文(「ツールの使用の許可を待っています」「質問への回答を待っています」「返答を終えて、入力を待っています」)が並び、押すと VS Code でその会話のタブが開いた。
  - `CLAUDE_CODE_ENTRYPOINT=claude-desktop` では、3つの場面とも通知が出なかった。
  - 前面が VS Code のとき(`foreground_is_vscode()` が True を返した直後)は、3つの場面とも通知が出なかった。
  - サブタスク4(マージの後のインストールの後に、VS Code の会話の画面で3つの場面を確かめる)は、SE が進める。

## レビュー

指摘なし
