# drop_closed_tasks_from_pl_summary.py

## 振る舞い

- 会話が圧縮される前(PreCompact。自動の圧縮・空いた後の圧縮・/compact のどれでも)に、会話の記録(`transcript_path`)で Skill ツールで最後に呼んだ task-team の役割の skill が `task-team-lead`(プラグインの名前を付けた `agent-config:task-team-lead` も同じ)なら、終わって報告まで済んだタスクの話を要約に書かず、進行中のタスク・まだ始めないタスク・まだ答えてもらっていない質問・これからの仕事のしかたについて頼まれたことを残すよう指示する文を、標準出力に書く。Claude Code は、これを要約への指示にする。(ADR 0216-1)
- 最後に呼んだ役割が PL でないとき、役割の skill を呼んだ記録が無いとき、記録が読めないときは、何も書かない。(ADR 0216-1)
- どの場合も exit 0 で終わり、圧縮を止めない。
