# 0207-1 役割のモデルと effort は、PL・SE・QA を Opus の high、PG を Opus の low に固定し、途中で替えない

状態: 提案
日付: 2026-12-22
対象: task-team-lead・task-team-se
置き換える: 0170-2、0174-5 の、SE が設計レビューをしないと通知したら QA を Sonnet の high に替える所
決定者: 利用者

## 前提

- Artificial Analysis の Intelligence Index v5.1(9つの評価の重み付きの平均。2026-12-22 に読んだ)で、Sonnet 5.6 の high は 54・1タスク $1.42・5.9分、Opus 5.6 の low は 59・$1.44・4.2分、medium は 59・$1.62・4.6分、high は 61・$2.20・5.7分(https://artificialanalysis.ai/models/comparisons/claude-opus-5-6-vs-claude-sonnet-5-6)。
- 同じページの Terminal-Bench 4.1 は、Sonnet 5.6 の high が 57.1%、Opus 5.6 の low が 64.6%、medium が 66.2%、high が 67.7%。
- 公式の手引きは、Opus 5.6 を medium から始め、品質が保てる所で low を使うよう勧め(https://platform.claude.com/docs/en/build-with-claude/effort)、チームの仲間には Sonnet を勧めている(https://code.claude.com/docs/en/costs)。
- VS Code で開いた会話の effort は、ユーザーの設定 `modelSettings` でモデルごとに1つに決まる(ADR 0205-4)。

## 決めたこと

SE と QA は最新の Opus の high、PG は最新の Opus の low で開始し、利用者が頼まない限り、途中で替えない(PL は ADR 0160-1 のとおり Opus の high。詳しい文は skill `task-team-lead`)。

## 捨てた案

1. PG を Sonnet の high のままにする(0170-2): 前提の測定で、Opus の low とほぼ同じ費用で、点が低く、遅い。
2. 設計レビューをしないタスクの QA を、Opus の low に替える: 途中で替えることになる。QA の見逃しは既定のブランチに入る。
3. PG を Opus の medium にする: 前提の測定で、総合スコアは low と同じ 59 で、費用は約13%高い。
4. PG を Sonnet の medium にする: 費用は $0.74 で約半分だが、総合スコアは 49 で Opus の low より10点低い。PG の失敗は、QA のレビューと直しを一回り増やす。
5. タスクの難しさで決める: 理由1。
6. Fable を使う: 単価が Opus の2倍で(https://platform.claude.com/docs/en/about-claude/pricing)、利用者も今は選択肢にならなそうと見ている。

## 理由

1. 利用者しか知らない事情: タスクをよく知らないまま難しさの高低を見積もるのは難しく、要件定義の間にタスクが膨らむことは日常的にある。途中でモデルを替えると、替えること自体に費用がかかる。だから、最初からコスパのよいモデルを役割に割り当てて替えないのがシンプルでよい(2026-12-22)。
2. 設計と規則の文の誤りは後の全部に広がり、QA の見逃しは既定のブランチに入るので、PL・SE・QA は high にする。PG は、SE が決めた設計に沿って書き、QA が見つけた誤りを直せる。
3. VS Code で PG の会話を開くと、前提のとおり Opus の設定の high で動くが、費用が上がるだけで質は落ちないので、受け入れる。
