"""PL の会話が圧縮される前に、終わったタスクの話を要約に残さないよう指示するフック(Claude Code の PreCompact フック)。

会話の記録(transcript_path)で最後に呼んだ役割の skill が task-team-lead のときだけ、要約への指示を標準出力に書く。
仕様は docs/specs/drop_closed_tasks_from_pl_summary.py.md。(ADR 0216-1)
"""
import sys

from hook_event import read_event
from reinject_team_skills_after_compact import LEAD, called_role

INSTRUCTIONS = """\
この会話は、複数のタスクのチームをまとめる PL の会話で、この後もずっと使い続ける。要約の目的は、進行中の仕事を続けるのに要ることだけを残すこと。次の指示は、要約の節ごとの指示(利用者の発言を全部並べるなど)より優先する。
- 終わって報告まで済んだタスクは、要約のどの節にも書かない。タスクの名前・経緯・結果・そのときの利用者の発言・直した誤り・コミットの id も書かない。
- 進行中のタスクと、まだ始めないタスクは、タスクごとに、タスク名・何をするか・今の段階・利用者を待っていること・子セッションの id・進み具合を見るためのリンク・利用者がそのタスクについて言ったことを残す。
- 利用者にまだ答えてもらっていない質問と、利用者に頼まれてまだ済んでいないことを残す。
- 利用者が、これからの仕事のしかたについて頼んだことを残す。
- skill と CLAUDE.md に書いてある手順は、圧縮の後に読み直すので書かない。
"""


def main() -> int:
    event = read_event()
    if event is not None and called_role(event.get("transcript_path") or "") == LEAD:
        sys.stdout.buffer.write(INSTRUCTIONS.encode("utf-8"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
