# 0183-no-brace-quote-shell-functions 夜に任せた子セッションが、Bash の組み込みの検査で利用者の許可を待って止まらない

ステータス: 検討待ち

## ゴール

task-team の子セッションが、バイパスのモードで任された作業を、Claude Code の組み込みの検査が出す許可の確認で止めずに進める。1回目の損: ほかのリポジトリのタスク（2026-12-15）で、PG が Bash に `s(){ echo "=== $1 $2"; sed -n "$2p" "$A/$1"; }` のような、波かっこの中に引用符があるシェルの関数を書き、検査「Contains brace with quote character (expansion obfuscation)」に引っかかって、利用者が許可するまで止まった。利用者は「これで止まっちゃうの、夜任せるときには辛いな」と言った。その PG にだけ、ファイルの一部は Read の offset と limit か Grep で読むよう伝え、規則にはしていない。
