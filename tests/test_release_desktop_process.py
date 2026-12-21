"""claude/vscode-team-list/release_desktop_process.py の、止める行を選ぶ所のテスト。

仕様は docs/specs/release_desktop_process.py.md。(ADR 0205-5)
プロセスの一覧・claude agents --json・記録の最後・止める操作は引数で差し替えるので small。
実行(この階層で): python -m unittest tests/test_release_desktop_process.py
"""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import release_desktop_process as target

SID = "11111111-2222-3333-4444-555555555555"
CODE = "C:\\Users\\Reo\\AppData\\Local\\Programs\\Microsoft VS Code\\Code.exe"
DESKTOP = "C:\\Program Files\\WindowsApps\\Claude_19.39161.4.0_x64__pzs8sxrjxfjjc\\app\\Claude.exe"
CLAUDE = "C:\\Users\\Reo\\.claude-multi\\accounts\\x\\claude-code\\2.1.353\\y\\claude.exe"
LAST_AT = 2_000_000


def row(pid, started=1_000_000, status="idle", session=SID):
    return {"pid": pid, "sessionId": session, "startedAt": started, "status": status}


def procs(*extra):
    """VS Code 側(pid 10・親 100)とデスクトップアプリ側(pid 20・親 200)の claude.exe。"""
    table = {100: target.Proc(1, CODE), 200: target.Proc(1, DESKTOP),
             10: target.Proc(100, CLAUDE), 20: target.Proc(200, CLAUDE)}
    table.update(dict(extra))
    return table


def last(entrypoint="claude-vscode", at=LAST_AT):
    return lambda session_id: target.Last(entrypoint, at)


class choose_pids(unittest.TestCase):
    def test_記録の最後をVSCodeが書き_デスクトップアプリ側がidleなら_その_pidだけを選ぶ(self):
        rows = [row(10), row(20)]
        self.assertEqual(target.choose_pids(rows, procs(), last()), [20])

    def test_記録の最後をデスクトップアプリが書いていれば_何も選ばない(self):
        rows = [row(10), row(20)]
        self.assertEqual(target.choose_pids(rows, procs(), last("claude-desktop")), [])

    def test_デスクトップアプリ側がbusyなら_選ばない(self):
        rows = [row(10), row(20, status="busy")]
        self.assertEqual(target.choose_pids(rows, procs(), last()), [])

    def test_デスクトップアプリ側のstartedAtが記録の最後より後なら_選ばない(self):
        rows = [row(10), row(20, started=LAST_AT + 1)]
        self.assertEqual(target.choose_pids(rows, procs(), last()), [])

    def test_デスクトップアプリ側が子のプロセスを持てば_選ばない(self):
        child = (30, target.Proc(20, "C:\\Windows\\System32\\cmd.exe"))
        rows = [row(10), row(20)]
        self.assertEqual(target.choose_pids(rows, procs(child), last()), [])

    def test_デスクトップアプリ側の子のプロセスがconhost_exeだけなら_選ぶ(self):
        console = (30, target.Proc(20, "C:\\Windows\\System32\\conhost.exe"))
        rows = [row(10), row(20)]
        self.assertEqual(target.choose_pids(rows, procs(console), last()), [20])

    def test_同じsessionIdにVSCode側の行が無ければ_選ばない(self):
        rows = [row(20)]
        self.assertEqual(target.choose_pids(rows, procs(), last()), [])


class release(unittest.TestCase):
    def test_読めないときは_何も止めずに空を返す(self):
        stopped = []
        agents = (0, json.dumps([row(10), row(20)]), "")

        def broken(args):
            raise OSError("読めない")

        self.assertEqual(target.release(run=lambda args: (1, "", "失敗"), run_command=broken,
                                        stop=stopped.append), [])
        self.assertEqual(target.release(run=lambda args: agents, run_command=broken, stop=stopped.append), [])
        self.assertEqual(stopped, [])


if __name__ == "__main__":
    unittest.main()
