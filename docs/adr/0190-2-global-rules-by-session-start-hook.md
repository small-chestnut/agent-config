# 0190-2 全体の CLAUDE.md と windows.md は、プラグインの SessionStart のフックが、起動・`/clear`・圧縮の後に読ませる

状態: 採用
日付: 2026-12-17
対象: 全体
決定者: Claude

## 前提

1. プラグインの根の CLAUDE.md は読み込まれない。プラグインが Claude に読ませられるのは、skill・output style・フックの出力(https://code.claude.com/docs/en/plugins/manifest-reference.md・https://code.claude.com/docs/en/plugins/components.md)。
2. SessionStart のフックは、起動(startup)・再開(resume)・`/clear`(clear)・圧縮(compact)・分岐(fork)の後に走り、出力をコンテキストに足す。1つの文は1万字までで、超えると、ファイルに逃がして先頭の2,000字だけを見せる(https://code.claude.com/docs/en/hooks.md)。
3. ADR の番号を消した全体の CLAUDE.md は約4,000字、windows.md は約600字(2026-12-17 に数えた)。
4. 要件 R5 は、リポジトリの CLAUDE.md に何も足さずに、全体のための規約がセッションの始めと圧縮の後に読まれることを求める。

## 決めたこと

プラグインのフック `load_global_rules.py` が、SessionStart の startup・clear・compact で、`claude/rules/CLAUDE.md` と、Windows のときだけ `claude/rules/windows.md` を、Claude に渡す。

## 捨てた案

1. skill にする: 読むかを Claude が決めるので、必ず読まれる(受け入れ条件 R5-1)にならない。
2. output style に書き足す: output style は1つしか選ばれず、リポジトリが別の output style を選ぶと規約が消える。
3. resume と fork でも渡す: 前の会話に同じ文が残っているので、2回入る。
4. windows.md を、どの OS でも渡す: Windows のほかでは要らない文で、OS はフックが確かに判定できる。

## 理由

プラグインの部品のうち、Claude の判断によらずに、セッションの始めと圧縮の後に文を読ませられるのは、SessionStart のフック。
