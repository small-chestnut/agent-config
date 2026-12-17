# 0124-1 agent-config のテストは、マージの前の検証のフックではなく、GitHub Actions が作業ブランチと main への push のたびに実行する

状態: 採用
日付: 2026-12-03
対象: 全体
置き換える: 0118-1・0118-3

## 決めたこと

agent-config の small と medium のテストは、GitHub Actions が、作業ブランチと main への push のたびに実行し、マージの前の検証のフック `require_verify_before_merge.py` と検証コマンドの一覧(`.claude/verify-commands.txt`)と、PC の全体の設定のフックの登録は消す。

## 捨てた案

1. フックを残し、agent-config の `.claude/settings.json` にだけ登録する(ADR 0121-1): agent-config だけの手作りの CI のツールが残る。利用者は、ツールそのものを無くすと決めた(タスク 0121 の分けたタスク T1)。
2. フックを残し、CI のサーバーの結果を見て、実行があればそれに任せる(ADR 0118-2 の捨てた案1): 手作りのツールが残り、0118-2 の理由2・3(push の直後にまだ実行が無い・push していないブランチに実行が無い)の穴も残る。
3. GitHub Actions を、PR(`pull_request`)でだけ実行する: PL は作業ブランチを手元で main にマージして push し、PR を作らないので、マージの前に実行されない。
4. GitHub Actions を、main への push でだけ実行する: 壊れた変更が、見つかる前に main に入る。全体の CLAUDE.md は、CI のサーバーがあれば、マージの前に small と medium を実行して成功を待つよう求める(ADR 0009-3・0092-1)。
5. Windows のランナーで実行する: テストは手を入れずに通るが、1分あたりの料金が Linux の約 1.7 倍(Linux 2 コア $0.006・Windows 2 コア $0.010)で、1回の実行もおよそ3倍かかる。直近 30 日のコミット 1371 から見込む月 500〜800 回の push で、無料プランの毎月 $12 の枠を超える見込み(https://docs.github.com/en/billing/managing-billing-for-your-products/managing-billing-for-github-actions/about-billing-for-github-actions)。利用者は、Linux のランナーにし、Linux で落ちるテスト(フック `check_rule_documents_changed_by_shell.py` が Linux の絶対パスを読まない)をこのタスクで通す方を選んだ(2026-12-03)。

## 理由

1. 利用者の言葉(2026-12-03、タスク 0121 の SE へ): 「もし今後やるんだったら、agent-configのCIをgithub actionsにすればいいのではないの？」「そうしたら、今回みたいにフックがどうこうという話にならないよね」「だって、「ふっく」が存在しないんだからさ」。agent-config だけの手作りの CI のツールが無くなれば、ツールをほかのリポジトリに渡すかどうかという問題そのものが起きない。
2. GitHub のリポジトリの CI は、GitHub Actions の push か PR のワークフローで実行するのが標準の形(https://docs.github.com/en/actions/writing-workflows/workflow-syntax-for-github-actions)。マージの前に速いテストを、マージの後に残りを実行する形(https://abseil.io/resources/swe-book/html/ch23.html)のうち、agent-config には large のテストが無い。main への push でも small と medium を実行するのは、PL が手元で作るマージコミットが、push の前にどこでもテストされないから。
3. PC の全体の設定から登録を消すので、一覧を持つほかのリポジトリ(リポジトリ A・リポジトリ B・リポジトリ C)でも、agent-config のフックがマージを止めなくなる。ほかのリポジトリでマージの前に成功を待つのは、全体の CLAUDE.md の指針と、リポジトリ自身の仕組み(ADR 0121-2 の理由3)。残る一覧は、タスク 0124 の分けたタスクで消す。
4. ADR 0113-1 の決めたこと(重複したコード・複雑度・変えた行のカバレッジを、lint とテストのコマンドの中で調べる)は変わらない。何を見るかと、どこで回すかは別の話(ADR 0121-2 の理由2)。
5. 0118-1 の、止める時点をターンの終わり・コミット・push でなくマージの前にする理由(テストが赤のままでもターンを終えて利用者に聞ける・節目のコミットができる)は、GitHub Actions でも保たれる。GitHub Actions は push のたびに実行するが、何も止めず、成功を待つのはマージの前だけ。
