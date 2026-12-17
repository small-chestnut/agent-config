# 0129-1 PL の会話が圧縮された直後に、インストールされている今の PL の skill と skill `task-team` の本文を、SessionStart フックが入れる

状態: 採用
日付: 2026-12-03
対象: reinject_lead_skill_after_compact.py

## 決めたこと

PL の会話が圧縮された直後(自動の圧縮と /compact)に、SessionStart フック(matcher `compact`)が、会話の記録で PL の skill を呼んだ会話だけを見分け、インストールされている今の PL の skill と skill `task-team` の本文を入れる。

## 捨てた案

1. 指示の文に頼る(PL の skill の description に「圧縮した直後に使う」と書く・圧縮の要約に読み直しを書く): 2026-12-03 に、両方があっても PL は読み直さず、古い本文で動いた。
2. PostCompact フックで入れる: 公式の hooks のページに、PostCompact の出力が会話に入るという記載が無い(https://code.claude.com/docs/en/hooks 。2026-12-03 に読んだ)。
3. どの会話でも入れる: SE・PG・QA と task-team でない会話に、要らない約 7,000 字を足す(このリポジトリの原則「要不要」)。
4. PL の skill を読んだときに、別のフックが印のファイルを書き、圧縮のフックがそれを見る: 消し時の決まらないファイルが増える。PL の skill を呼んだ事実は、会話の記録に既にある。
5. 本文を入れずに「読み直す」とだけ知らせる: 読み直すかが、また Claude に任される(捨てた案 1 と同じ)。
6. SE・PG・QA の会話にも、それぞれの skill を入れる: 利用者が PL だけにすると決めた(2026-12-03)。/compact を毎回の報告で送るのは PL だけで、SE・PG・QA は1つのタスクの間だけ動く会話なので圧縮されにくい。

## 理由

1. 圧縮の後に付け直される skill の本文は、最後に呼んだときの本文で、ファイルを読み直さない(https://code.claude.com/docs/en/skills の「Skill content lifecycle」。2026-12-03 に読んだ)。呼んだ後のインストールで中身が替わっても、古いまま。フックは、そのときのファイルを読む。
2. フックが前に入れた文は、圧縮で要約に畳まれる(https://code.claude.com/docs/en/context-window の「What survives compaction」。2026-12-03 に読んだ)。skill `task-team` の本文は、フック `add_team_skill_to_team_roles.py` が入れた文なので、PL の会話でも圧縮の後に残らない。
3. compact の SessionStart フックの出力は、圧縮の後の会話に入り、自動の圧縮でも手動の /compact でも動く。圧縮の後に大事な文脈を入れ直す方法として、公式が勧めている(https://code.claude.com/docs/en/hooks-guide の「Re-inject context after compaction」、https://code.claude.com/docs/en/hooks の SessionStart。2026-12-03 に読んだ)。
4. 毎回必ずする作業は、プロンプトに書かずにフックに任せる(ADR 0071-1)。圧縮の後の読み直しも、毎回必ずする作業。
