# 0141-1 agent-config の Python のコードは、ruff と jscpd(記録した既存の重複を除く)で lint し、変えた行のカバレッジを coverage と diff-cover で調べて、GitHub Actions で実行する

状態: 採用
日付: 2026-12-05
対象: 全体

## 前提

1. agent-config のコードは、フック・`copy_into_repo.py`・skill のスクリプトの Python がほとんどで、ほかは、かんばんのページ(`.claude/skills/team-kanban-page/index.html`)の JavaScript と、`install.ps1`・`install.sh` だけ(2026-12-05)。
2. agent-config のテストは GitHub Actions の Linux のランナーが push のたびに実行し、マージの前の検証のフックは無い(ADR 0124-1)。
3. medium のテストの多くは、フックを別のプロセスとして動かして確かめる(2026-12-05 に 35 か所)。

## 決めたこと

Python のコードを、lint のコマンドでは ruff(既定のルールに C901・PLR2004 を足し、既にある違反は `--add-noqa` で抑止)と jscpd(既にある重複はベースラインのファイルに記録)で、テストのコマンドでは coverage(別のプロセスも測る)と diff-cover(main との差分の行が 80% 以上)で調べ、GitHub Actions で両方を実行する。

## 捨てた案

1. 重複を pylint の `duplicate-code` で調べる: 既にある重複を記録して除く仕組みが無く、今の重複をみな消すか、ルールを止めるしかない。利用者は、今の違反を消すのを分けたタスクにすると決めた(タスク 0141 の T1)。
2. jscpd を、ファイルに記録せず `--baseline-from-ref origin/main` で比べる: main に入った重複は、それ以後、黙って既にある重複として扱われ、main への push の実行では何も比べない。抑止しているものがファイルに無いので、T1 で一括抑止を外したことを確かめる所が無い。
3. 複雑度を radon で調べる: ruff はマジックナンバーのために要り、複雑度も同じ ruff の C901 で調べれば、道具も抑止のやり方(`# noqa`)も1つで済む。radon は真偽の演算子も数えるので、同じコードで 10 を超える関数が 12(ruff は 2)になり、ruff の既定の上限 10 と数え方が違う。
4. C901・PLR2004 だけを選び、ruff の既定のルールを使わない: 例外の握りつぶし・使われていないコードは、ruff の既定のルールで止まる前提で、全体の CLAUDE.md の規則から外した(ADR 0113-1 の捨てた案3)。
5. かんばんのページの JavaScript と、`install.ps1`・`install.sh` も調べる: Python の道具では調べられない。JavaScript には ESLint と HTML の中のスクリプトを読むプラグインが、変えた行のカバレッジにはまだ無い JavaScript のテストの仕組みが要る。PowerShell と sh の linter(PSScriptAnalyzer・ShellCheck)には、マジックナンバーと複雑度のルールが無い。
6. 環境構築をスクリプトにせず、`pip install -r requirements-dev.txt` の1つのコマンドを CLAUDE.md に書く: 全体の CLAUDE.md は、環境構築を1つのスクリプトにまとめ、CLAUDE.md から指すよう求める。jscpd に要る Node.js があるかも、コマンドだけでは確かめられない。

## 理由

1. 全体の CLAUDE.md は、マジックナンバー・重複したコード・複雑度を lint のコマンドで、変えた行のカバレッジをテストのコマンドで調べ、既にある違反を除いて、新しく書くコードから止めるよう求める(ADR 0106-2・0113-1)。道具の選び方は、ADR 0106-2・0113-1 の理由3にある公式の機能(ruff の `--add-noqa`、jscpd の `--baseline`・`--fail-on-new-clones`、diff-cover の `--fail-under`)に沿う。
2. coverage 7.10 から、設定の `[run] patch = subprocess` だけで、別のプロセスとして動かした Python も測れる(https://coverage.readthedocs.io/en/latest/subprocess.html)。2026-12-05 に SE が試し、medium のテストが別のプロセスで動かすフックも測れること(フックのカバレッジが 84〜99%)と、テストで通らない行を足すと diff-cover が失敗することを確かめた。
3. jscpd 5.4.3 で、ベースラインのファイルを作ったあと、今のコードでは成功し、既にある関数を写したファイルを足すと失敗することを、2026-12-05 に SE が試して確かめた(`--baseline`・`--fail-on-new-clones` の説明は `jscpd --help`)。
4. しきい値は、Clean as You Code の既定の品質ゲート(Sonar way)の、新しいコードのカバレッジ 80% 以上(ADR 0113-1 の理由6)と、ruff の複雑度の既定の上限 10(https://docs.astral.sh/ruff/settings/#lint_mccabe_max-complexity)。
5. テストと lint は GitHub Actions が push のたびに実行し、マージの前に成功を待つのは全体の CLAUDE.md の指針(ADR 0124-1・0124-2)。lint と変えた行のカバレッジも同じ所で実行すれば、新しい仕組みは要らない。
