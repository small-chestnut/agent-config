# 0190-3 paths 付きの規則(claude-md.md・test-size.md)は、skill にする

状態: 採用
日付: 2026-12-17
対象: 全体
決定者: Claude
置き換える: 0090-2

## 前提

1. プラグインの部品に、rules は無い(https://code.claude.com/docs/en/plugins/manifest-reference.md)。
2. 公式の手引きは、プラグインで指示を読ませるには skill にすると書く(https://code.claude.com/docs/en/plugins/components.md)。
3. ADR 0090-2 は、特定のファイルを扱うときにしか要らない規則を、全体の CLAUDE.md に置かないと決めた。

## 決めたこと

`claude/rules/claude-md.md` と `claude/rules/test-size.md` を、skill `claude-md` と `test-size` にし、使う場面を description に書く。

## 捨てた案

1. 全体の CLAUDE.md に戻す: 要らない作業でも毎回読ませる(ADR 0090-2 の理由)。
2. ファイルを読んだときに、フックが規則を渡す: Claude Code の paths の仕組みを、フックで作り直すことになる。

## 理由

プラグインで、要るときだけ読ませる仕組みは skill。
