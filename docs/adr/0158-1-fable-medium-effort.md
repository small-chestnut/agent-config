# 0158-1 Fable にする仕事は、Fable 5.2 の medium で動かし、high は使わない

状態: 置き換え済み(0170-2)
日付: 2026-12-13
対象: task-team-model-assignment・task-team-lead
置き換える: 0065-1 の、Fable の effort を high にする所

## 前提

- Anthropic のページの数値で、Fable 5.2 の medium は、社内のコーディングで 88.9%($1.34/回)、欠陥検出で F1 0.877($378/回)。Opus 5.5 の high は、同じ順に 88.4%($1.38/回)、0.850($236/回)。Fable の medium が Opus の high を上回るので、ADR 0065-1 の捨てた案6 の「Opus 5.5 の high を越える effort にする」に合う(https://platform.claude.com/docs/en/about-claude/models/optimizing-for-cost-and-intelligence.md 。2026-12-13 に読んだ)。
- 同じページで、Fable 5.2 の high は、同じ順に 93.5%($5.39/回)、0.909($563/回)。
- ADR 0065-1 の捨てた案6 が比べた SWE-bench Pro には、Fable 5.2 の medium の数値が無い(low 94.6%・high 96.3%、Opus 5.5 の high 95.5%)。

## 決めたこと

Fable にする仕事は、`claude-fable-5-2` の medium で動かし、規則に high を使う場合を書かない(詳しい文は skill `task-team-model-assignment`・`task-team-lead`)。

## 捨てた案

1. 今のまま high にする(ADR 0065-1): 社内のコーディングで、medium から high に上げると、点は 4.6 上がり、費用は約4倍になる。利用者の言葉「1セッションで何百ドル飛ぶことやら」。
2. medium を既定にし、QA が設計の誤りを指摘したら high に上げる(PL の案): 利用者が「highはやめない？流石に」と退けた。
3. high は、利用者が頼んだときだけ使う(PL の案): 利用者が「いや、だから、highはやめない？という」と退けた。利用者の指示は規則より先に効くので、書いても振る舞いが変わらない。
4. low にする: ADR 0065-1 の捨てた案6 のとおり、SWE-bench Pro で、Fable 5.2 の low(94.6%)は Opus 5.5 の high(95.5%)を越えない。利用者も medium を選んだ。

## 理由

1. 利用者しか知らない事情: 利用者は「fableに上げる場合でも中にしたい」と出し、「highはやめない？流石に　それやると、1セッションで何百ドル飛ぶことやら」と決めた(0158 の要件のヒアリングの前の、PL とのやりとり)。
2. 利用者が貼った表(Google Antigravity の料金での、ほかの AI の回答)では、Fable の medium から high への1点あたりの費用は約 $0.88 で、Opus の同じ段の約3.5倍、Sonnet の約11倍。medium の行は、ほかの出典で確かめていない。
3. Fable の medium でも、前提のとおり Opus 5.5 の high を上回るので、Opus で足りない仕事を Fable に上げる意味は残る。
