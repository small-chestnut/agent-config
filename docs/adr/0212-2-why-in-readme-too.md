# 0212-2 システムを作る理由は、CLAUDE.md の1行目の命題と、README の冒頭の両方に書く

状態: 提案
日付: 2026-12-27
対象: 全体
置き換える: 0084-5 の、「なぜ」を命題と ADR とコミットメッセージにだけ置く所のうち、システムを作る理由
決定者: Claude

## 前提

1. README は、Claude の作業では自動で読まれない(ADR 0152-1 の前提2)。

## 決めたこと

システムを作る理由は、リポジトリ直下の CLAUDE.md の1行目の命題と、README の冒頭の両方に書く。

## 捨てた案

1. README には書かず、CLAUDE.md の1行目を見るよう案内する: README だけを読んだ人に、何のためのアプリかが分からない。
2. README にだけ書く: 自動で読まれないので、Claude が命題として使えない(ADR 0097-1 の捨てた案1)。

## 理由

1. 読む相手が違う。命題は Claude が作業の判断の基準として毎回読み、README は人がリポジトリを開いて最初に読む。
2. README は、何をするものか・なぜ役に立つかを書く所(https://docs.github.com/ja/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/about-readmes)。
3. 片方だけを直して食い違うおそれ(ADR 0097-1 の捨てた案3)は残るが、システムを作る理由は、めったに変わらない。
