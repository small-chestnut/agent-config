# 0195-settings-deny Claude に .claude/settings.json を書き換えさせない規則の見直し

ステータス: 利用者の操作待ち(設定の3行を消す)
PC: Reo-Desktop

## 進捗

- 利用者待ち: `~/.claude/settings.json` の3行を消してもらう [settings-deny PG](#local_f5503976-ec71-4df7-a594-682c48b9444d)
- [x] 1. やり方を決める(完了条件: 規則をどうするかを利用者が決め、要件に書いてある)
- [/] 2. 設定ファイルを書き換えるとき、止めずに確認の画面を出す(依存: 1)(完了条件: テスト一覧のテストが通り、既定のブランチにマージしてある)
- [/] 3. 利用者の PC の設定から、同じ止める規則を消してもらう(依存: 1)(完了条件: この PC で、手順 D4 の消えたかを確かめるコマンドが期待どおりの結果を出す)

## ゴール

Claude に `.claude/settings.json` を書き換えさせない deny の規則を、利用者の手間と安全の釣り合う形にする。

範囲外: LogiFee などほかのリポジトリの `.claude/settings.json` に写して残っている止める規則を消すこと(そのリポジトリのタスク)。

## 要件

### R1 Claude Code の設定ファイルの書き換えは、止めずに利用者に確かめる

- 要件: プラグインのフックの規則 `Edit(**/.claude/settings.json)`・`Edit(**/.claude/settings.local.json)`・`Edit(~/.claude/settings.json)` を、止める規則から、利用者に確かめる規則にする。
- 決定者: 利用者
- なぜ: 止めたままだと、設定を書く必要があるたびに利用者が中身を手で置き換えることになり面倒。一方、無条件に書き換えさせるのはよくないので、確認を挟む。
- 受け入れ条件 R1-1: 3つの規則のどれかに当たるファイルを Edit・Write・MultiEdit・NotebookEdit で書こうとすると、フックが `ask` を返す。
- 受け入れ条件 R1-2: 確認の画面の理由に、Claude Code の設定を変える操作なので確かめることと、当たった規則が出る。

### R2 グローバルの CLAUDE.md の書き換えは、止めたまま残す

- 要件: `Edit(~/.claude/CLAUDE.md)` は、止める規則のまま残す。
- 決定者: Claude
- なぜ: 利用者が話題にしたのは settings の書き換えの手間で、CLAUDE.md は別の話。
- 受け入れ条件 R2-1: `~/.claude/CLAUDE.md` を書こうとすると、フックが `deny` を返す。

### R3 利用者の PC の設定に残る同じ止める規則を、利用者が1行のコマンドで消せる

- 要件: 利用者の `~/.claude/settings.json` の deny にある R1 の3つの規則は、フックを直しても先に止めるので、利用者が、どの PC でも、1行のコマンドを走らせるだけで消せるようにする。Claude はこのファイルを書けないので、走らせるのは利用者。
- 決定者: 利用者
- なぜ: 手で行を探して消すのは面倒で、旧 agent-config を入れていた PC がほかにもあり、一発で済ませたい。
- 受け入れ条件 R3-1: コマンドを走らせると、3つの規則だけが消え、`Edit(~/.claude/CLAUDE.md)` とほかの設定は残り、元のファイルが `settings.json.bak` に残る。
- 受け入れ条件 R3-2: 3つの規則が無い PC で走らせても、ファイルを変えない。

### 分けたタスク

### 決まっていない問い


## 設計

### ADR

- `docs/adr/0195-1-ask-before-editing-settings.md`(提案)。0190-4 の一部を置き換える。

### 置くファイルと名前・データ

- D1 `claude/hooks/block_irreversible_operations.py`(R1・R2)
  - `DENY`(21〜66行)から、`"Edit(~/.claude/settings.json)"`・`"Edit(**/.claude/settings.json)"`・`"Edit(**/.claude/settings.local.json)"` の3行を消す。`"Edit(~/.claude/CLAUDE.md)"` は残す(R2)。
  - 3つの規則を、設定ファイルを書く聞く規則の組として新しく置き、コメントの末尾に `(ADR 0195-1)` を付ける。名前は PG が決める。
  - その組に当たったときの理由は、次の一字一句(`{rule}` に当たった規則が入る)。今の `ASK_REASON` とは別の文にする(R1-2)。
    `Claude Code の設定(許可の規則・フックなど)を変える操作なので、利用者に確かめる(当たった規則: {rule})。`
  - `judge`(119〜127行)は、止める規則 → 今の聞く規則 → 設定ファイルの聞く規則の順に当て、最初に当たったもので返す。止める規則にも当たれば止める、は今のまま。
- D2 `docs/specs/block_irreversible_operations.py.md`(R1・R2)は、この設計のコミットで直してある。
- D3 `README.md` の「取り返しのつかない操作を止める」の表(22〜26行)の、`block_irreversible_operations.py` の行の下に、次の行を足す(R1)。
  `| Claude Code の設定ファイルの書き換えは、止めずに利用者に確かめる | [block_irreversible_operations.py](claude/hooks/block_irreversible_operations.py) |`

### 手順

- D4 利用者が、各 PC の PowerShell で、次の1行を走らせる(R3)。SE が利用者に渡してある。Claude はこのファイルを書けない(同じ規則で止まる)ので、PG は走らせず、迂回しない。走らせる時期は、マージの前でも後でもよい(フックが直る前に消しても、フックが止める)。

  ```powershell
  python -X utf8 -c "import json,pathlib,shutil; p=pathlib.Path.home()/'.claude'/'settings.json'; d=json.loads(p.read_text(encoding='utf-8-sig')); r={'Edit(~/.claude/settings.json)','Edit(**/.claude/settings.json)','Edit(**/.claude/settings.local.json)'}; o=d.get('permissions',{}).get('deny',[]); n=[x for x in o if x not in r]; b=str(p)+'.bak'; n!=o and [shutil.copy(p,b), d['permissions'].__setitem__('deny',n), p.write_text(json.dumps(d,indent=2,ensure_ascii=False)+chr(10),encoding='utf-8')]; print(len(o)-len(n),'行を消した。'+('元のファイル: '+b if n!=o else '変更なし'))"
  ```

  - SE が、ホームのフォルダを試しのフォルダに向けて、この PC の設定の写しで走らせ、3行だけが消え、2回目は「0 行を消した。変更なし」になることを確かめてある(R3-1・R3-2)。
  - PG は、利用者が走らせた後、この PC で、消えたかを確かめるコマンド `python -X utf8 -c "import json,pathlib;d=json.loads(pathlib.Path.home().joinpath('.claude/settings.json').read_text(encoding='utf-8'));print([r for r in d['permissions']['deny'] if r.startswith('Edit(')])"` が `['Edit(~/.claude/CLAUDE.md)']` だけを出すことを確かめる(R3-1)。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| 直す: `tests/test_block_irreversible_operations.py` の `test_止める例` から、`.claude/settings.json` と `.claude/settings.local.json` の2例を消す(`~/.claude/CLAUDE.md` の例は残す) | small | R2-1 |
| 足す: 同じファイルに `test_設定ファイルを書くときは聞く`。Edit で `/work/repo/.claude/settings.json`、Write で `C:\work\repo\.claude\settings.local.json`、MultiEdit でホームの `.claude/settings.json`、NotebookEdit で `notebook_path` が `/work/repo/.claude/settings.json` を書くと `ask` で、理由が D1 の文に当たった規則を入れたものに一致する | small | R1-1・R1-2 |

### サブタスクの前提

## 実装

- D1 `claude/hooks/block_irreversible_operations.py`: `DENY` から3行を消し、`ASK_SETTINGS`(3行・コメント末尾に `(ADR 0195-1)`)と `ASK_SETTINGS_REASON`(設計の一字一句)を置いた。`judge` は止める規則 → `ASK` → `ASK_SETTINGS` の順。`Edit(~/.claude/CLAUDE.md)` は `DENY` に残した。
- D3 `README.md` の表に設計の行を足した。
- テスト(`tests/test_block_irreversible_operations.py`): `test_止める例` から2例を消し、`test_設定ファイルを書くときは聞く`(Edit・Write・MultiEdit・NotebookEdit)を足した。先に書いて4件の失敗を確かめてから実装した。
- 実行した結果: `python -m unittest tests/test_block_irreversible_operations.py` は 7 件成功。`python -m unittest discover -s tests -p "*test_*.py"`(small と medium の全部)は 170 件成功。`python scripts/lint.py` は終了コード 0(クローン 0 件)。
- D4(利用者が `~/.claude/settings.json` の3行を消す。サブタスク 3)は、まだ頼んでいない。実装レビューの後に頼む。

## レビュー

- [x] 設計と ADR 0195-1 の前提は、auto モードを扱っていない。hooks の手引き(https://code.claude.com/docs/en/hooks の「PreToolUse `ask` decisions in auto mode」)は、auto モードでフックが ask を返しても、保護された場所への書き込み(`.claude` の下の設定ファイルを含む)は「The classifier can deny one of these calls before any prompt appears.」と書く。利用者が auto モードで作業すると、R1 で確認の画面が出ず止まることがあり、ゴールの手間が減るかが設計で確かめられていない。(CLAUDE.md の安全の原則に関わるので、修正を頼まず通知する)
- [x] ADR 0195-1 の捨てた案 2「規則から外す: 許可の規則やフックが、利用者の知らないうちに書き換わりうる」は、事実と食い違う所がある。Claude Code は、フックが無くても、`.claude` の下の設定ファイルへの書き込みを、default と acceptEdits では確認し、auto では分類器が決め、bypassPermissions では通す(https://code.claude.com/docs/en/permission-modes の「Protected paths」)。知らないうちに書き換わりうるのは auto と bypassPermissions だけ。(CLAUDE.md の安全の原則に関わるので、修正を頼まず通知する)
- [x] Nit: 受け入れ条件 R1-1 は NotebookEdit も挙げるが、テスト一覧の `test_設定ファイルを書くときは聞く` は Edit・Write・MultiEdit だけを試す。
  - 直した所: 利用者が、auto モードでは確認の画面の前に止まることがあると分かった上で、確認有りで進めると決めた。ADR 0195-1 の前提3・4・理由1と捨てた案2を直し、テスト一覧に NotebookEdit の例を足した。
- 実装のレビュー: 指摘なし
