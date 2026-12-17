# 0073-1 タグの無いテストフレームワークでは、medium と large のテストのファイル名のプレフィックスに `medium_`・`large_` を付ける

状態: 採用
日付: 2026-11-17
対象: 全体
置き換える: 0009-2 の、タグの無いテストフレームワークでファイル名に `.medium`・`.large` を入れる所

## 決めたこと

全体の CLAUDE.md(`claude/CLAUDE.md`)の、タグの無いテストフレームワークでのテストサイズの印を、ファイル名の中の `.medium`・`.large` から、ファイル名のプレフィックスの `medium_`・`large_` に替える。

## 捨てた案

1. 今のまま、ファイル名に `.medium`・`.large` を入れる: Python の unittest は、ファイル名が識別子でないテストを読まず、エラーも出さない。2026-11-17 にローカルの Python 3.14 で、`test_x.medium.py` は `-p "*.medium.py"` でも0件だった。
2. 既定のパターンのプレフィックスの後ろに印を入れる(`test_medium_<対象>.py`): unittest の既定のパターン `test*.py` で拾われるが、`-p` には除く除外するパターンが無いので、small だけを選んで実行するコマンドが作れない(ADR 0072-1 の捨てた案2 と同じ)。
3. ファイル名のサフィックスに `_medium`・`_large` を付ける: Go は `*_test.go` で終わるファイルだけを、Jest は既定で `.test.js`・`.spec.js` などで終わるファイルだけをテストとして拾う。サフィックスのパターンを決めるテストフレームワークで、印を付けたテストが実行されない。
4. 印を `_medium` のように記号から始めるか、区切りに `-` を使う: Go は `_` か `.` で始まるファイルを無視し、`-` は Python の識別子に使えない。
5. パターンを決めず、「テストフレームワークがテストとして拾うパターンで、ファイル名に印を入れる」とだけ書く: 拾われるかを書く人がテストフレームワークごとに調べることになり、今の規則と同じく拾われないパターンを選びうる。grep で探す語もリポジトリごとに割れる。
6. テストサイズごとにフォルダを分ける: ADR 0009-2 の捨てた案1 と同じく、テストを確かめる対象のモジュールのフォルダに置く規則(skill `module-layout`)とぶつかる。

## 理由

1. `medium_`・`large_` は英字で始まり、英数字と `_` だけでできているので、プレフィックスに付けても、ファイル名はテストフレームワークが読める名前のまま(Python の識別子の規則にも、Go が無視する名前の規則にも当たらない)。Jest と Node.js のテストランナーの既定のパターン(`.test.js` などで終わる名前)と、Go の `*_test.go` は名前のサフィックスで決まるので、プレフィックスの印を付けても既定のパターンで拾われる。
2. 既定のパターンが名前のプレフィックスを決めるテストフレームワーク(unittest の `test*.py`)では、印を付けたテストは既定のパターンから外れ、リポジトリ直下の CLAUDE.md の「small と medium」「large」のコマンドでパターンを広げたときだけ拾われる(全体の CLAUDE.md の、small だけ・small と medium・large を実行するコマンドの規則)。外れることで、small だけは既定のパターンのまま選べる。`.medium` はパターンを広げても拾われないが、`medium_` は広げれば拾われる。この違いが、印を付けたテストが実行されなくなるかどうかを分ける。
3. 出典: Python unittest の Test Discovery 節「their filenames must be valid identifiers」(https://docs.python.org/3/library/unittest.html#test-discovery)、Go の Test packages 節「Files whose names begin with "_" … or "." are ignored.」(https://pkg.go.dev/cmd/go)、Jest の testMatch(https://jestjs.io/docs/configuration#testmatch-arraystring)、Node.js のテストランナー(https://nodejs.org/api/test.html#running-tests-from-the-command-line)。
4. agent-config の中では、ADR 0072-1 で同じパターン(`medium_test_<対象>.py`)にし、small だけ(既定の `test*.py`)と small と medium(`-p "*test_*.py"`)を選んで実行できている。2026-11-17 にローカルで、`medium_test_y.py` は既定のパターンでは拾われず、`-p "*test_*.py"` で拾われた。
5. 印が名前のプレフィックスに決まった語で付くので、grep で `medium_`・`large_` を探せば見つかる(ADR 0009-2 の理由2)。
