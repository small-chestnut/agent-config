# 0159-3 PL は、マージの後の CI を待たずに次をマージし、赤をテストごとに見て、新しく赤にしたマージを revert する

状態: 採用
日付: 2026-12-13
対象: task-team-lead

## 前提

- PL は、バックグラウンドのシェルで処理を実行せず(ADR 0034-3)、待つ間に自分を呼び出さない(ADR 0157-1 は却下)。このため、マージの後の CI の結果は、PL が次に動くときにしか見られない。

## 決めたこと

PL は、前のタスクのマージの後の CI の結果を待たずに次のタスクをマージしてよく、マージの後の CI の赤をテストごとに見て、そのマージで新しく赤になったテストがあればそのマージを revert して、そのタスクの SE に渡し、それが共同開発者のマージでも聞かずに revert して利用者に伝え、revert の後も赤のままのテストがあってもマージを止めない(詳しい文は skill `task-team-lead`)。

## 捨てた案

1. マージの後の CI の結果が出るまで、次のタスクをマージしない: CI が1時間かかるリポジトリや、共同開発者がマージして、どれだけ待てばよいか分からないリポジトリで、終わったタスクを入れられない。赤が出ると、そのタスクを直し終えるまで、ほかのタスクのマージが止まる。
2. revert せず、直し終えるまで既定のブランチを赤のままにする: 後からマージしたタスクの CI も赤になり、どのタスクの変更で赤なのかが、PL に分からなくなる。
3. 共同開発者のマージは revert せず、利用者に伝えるだけにする: 共同開発者が対応しないと、既定のブランチが赤のままになり、後からマージしたタスクも終われない。
4. 共同開発者のマージは、revert してよいかを利用者に聞いてから revert する: 利用者は、ほぼ「はい、やって」と答えるので、聞くだけ待ちが増える。
5. 赤を実行ごとに見て、最後に成功した実行の後で最初に赤になった実行のマージを revert する(この ADR の前の版): revert の後も赤のままだと、revert 済みのマージをまた指し、次のマージを続けるかが決まらない(QA の設計レビュー)。
6. revert の後も赤のままなら、緑に戻るまでマージを止める(Chromium がツリーを閉じる形): 赤が直るまで、ほかのタスクの列が止まる。

## 理由

1. 利用者しか知らない事情: 利用者は、待つ形は筋が通るが、レジでお金が足りずに慌てているお客さんの買い物が終わるまで、後ろの列が待つことになる、と考え、待たずにマージして赤なら revert する形を選んだ(2026-12-13)。
2. 壊れたビルドは、直すのに時間がかかるなら revert して、ほかの人がマージできるようにする(Thoughtworks「five ways go wrong with continuous integration」、https://www.thoughtworks.com/en-gb/insights/blog/continuous-delivery/five-ways-go-wrong-with-continuous-integration)。Google も、マージの後の赤の原因の変更を突き止めて revert する(「SafeRevert: When Can Breaking Changes be Automatically Reverted?」、https://research.google/pubs/saferevert-when-can-breaking-changes-be-automatically-reverted/)。
3. 利用者しか知らない事情: 共同開発者が入れた作業は、利用者が基本的に関知していないので、revert してよいかを聞かれても、ほぼ「はい、やって」と答える(2026-12-13)。Google も、原因の変更を誰の変更でも自動で revert する(理由2の SafeRevert)。
4. 利用者しか知らない事情: 利用者は、revert の後も赤のままのとき、緑に戻るまで止める形でなく、テストごとに見て続ける形を選んだ(2026-12-13)。Google は、赤を壊れたテストごとに見て、原因の変更を1つずつ探す(「Flake Aware Culprit Finding」、https://hackthology.com/flake-aware-culprit-finding.html)。テストごとに見れば、前から赤のテストがあっても、後のマージが新しく赤にしたテストを見分けられる。
5. revert したマージの作業ブランチをそのままマージし直しても、revert した変更は戻らない。戻すには revert を revert する(git の文書「revert a faulty merge」、https://git-scm.com/docs/howto/revert-a-faulty-merge.html)。
