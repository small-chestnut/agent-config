命題(このリポジトリ): ほかのリポジトリで作業するときに読み込まれる agent-config の文章(全体の CLAUDE.md・skill)は、あるべきものを、あるべき量だけ持つ。(ADR 0105-4・0097-1)
命題(開発の進め方): AI 駆動開発の最適化。(ADR 0061-2・0097-3)
原則(正否): 文章は、IT のベストプラクティスに沿う。(ADR 0105-4)
原則(要不要): 文章は、無くても Claude ができることを持たない。(ADR 0105-4)

規約は、命題・原則・目的・規則の順に、上の階層から下の階層を導いて書く。(ADR 0097-2・0111-1)
階層に分けるのは、上の階層を読めば、規則がなぜあるかが分かり、規則に無いことでも意図どおりに動けるようにするため。(ADR 0097-2)
安全・人間側の最適化・AI 側の最適化の原則は開発の進め方の命題から、ほかの原則はこのリポジトリの命題から導く。(ADR 0097-3)
上の階層に反する下の階層は、下の階層が誤り。(ADR 0090-3)

このリポジトリの目的・今ある機能の一覧・構成は README.md にある。(ADR 0152-1)

- medium のテストは、ファイル名に、プレフィックス `medium_` を付ける。`medium_` の付いていないテストは small。(ADR 0072-1)
- 環境構築は、リポジトリのルートで `python scripts/setup_dev_env.py`(Node.js が要る)。(ADR 0141-1)
- small だけは、リポジトリのルートで `python -m unittest discover -s tests`。(ADR 0072-1・0147-1)
- small と medium は、`python -m unittest discover -s tests -p "*test_*.py"`。large のテストは無い。(ADR 0072-1・0147-1)
- 変えた所のテストだけは、`python -m unittest tests/<テストのファイル>.py`(いくつもなら空白で並べる)。
- lint は、`python scripts/lint.py`。(ADR 0141-1)
- プラグインを試すのは、`python scripts/build_plugin.py <出力先>` の後に `claude --plugin-dir <出力先>/plugin`。(ADR 0190-6)
- ADR の「対象」に書くモジュールの名前は、skill の名前か hooks のファイル名。いくつもに及ぶなら「全体」。
- 全体の CLAUDE.md の安全の原則には、deny とフックに届く前に安全な行動を選ばせる文と、利用者に確かめずに消してよいファイルや変更を示す文だけを置く。(ADR 0214-1)
- 全体の CLAUDE.md には、利用者が頼んだ本番の作業を断らせる文を置かない。
- 全体の CLAUDE.md は、目的「利用者の意図が、取り違えられたり、知らないうちに覆されたりしない」と、その下にあった2つの規則(二通りに読める発言は1回だけ聞く・採用した ADR の理由と逆向きの依頼は撤回するかを1回だけ聞く)を、消したままにする。(ADR 0126-2・0140-1)
- main にマージか revert を push した SE は、その push の GitHub Actions のジョブ `publish-plugin` が終わった後に、`claude plugin marketplace update agent-config` と `claude plugin update agent-config@agent-config` を走らせる。(ADR 0191-2)
- このリポジトリには、誰にでも寄与するものだけを置く。(ADR 0189-1・0191-1)
- task-team の skill(task-team・task-team-lead・task-team-se・task-team-pg・task-team-qa)で、ある作業をする役割を変えたタスクの SE は、マージの後のインストールを終えたら、`~/.claude/projects/` の下の全部のプロジェクトの自動メモリのうち、前の役割がその作業をすると書いた所を今の役割に直し(直すと何も残らないメモリは消し、`MEMORY.md` のその行も合わせ)、タスクが終わったことを PL に知らせる通知に、変えた作業・前の役割・今の役割と、変えた skill の名前を書く。(ADR 0176-1)
- PL は、SE が終わりの通知に、変えた作業・前の役割・今の役割と skill の名前を書いてきたら、そのターンで、`list_sessions`(linked)のうち、そのタスクのチームを除き、アーカイブしていない SE・PG・QA の全部に、それを言い換えずに送って、前に送った依頼文とぶつかる所はこれに従い、その skill のうち自分の役割のものと task-team を読み直すよう添え、自分も task-team と task-team-lead を読み直す。(ADR 0176-1)
