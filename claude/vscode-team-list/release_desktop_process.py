"""VS Code で話した会話の、デスクトップアプリ側の利用者を待っているプロセスを止める。チームの一覧の拡張機能が、一覧を読み直すたびに動かす。

止めた pid を JSON の配列にして標準出力に1行で出す。読めないときは何も止めずに `[]` を出す。
仕様は docs/specs/release_desktop_process.py.md。(ADR 0205-5)
"""
import glob
import json
import os
import signal
import sys
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import NamedTuple

from account import SESSION_ID
from desktop_sessions import SHAPE_ERRORS, UTF8_OUTPUT, run_command
from emit_json import emit
from team_list import AgentsError, fetch_agents, projects_dir, run_claude

TAIL_BYTES = 4 * 1024 * 1024  # 記録の最後の会話の行を探すために、後ろから読む大きさ
CONVERSATION_TYPES = ("user", "assistant")
VSCODE_ENTRYPOINT = "claude-vscode"
# `Get-CimInstance` は、ExecutablePath を読めないプロセスに空を返す
WINDOWS_PROCESSES = ["powershell", "-NoProfile", "-Command",
                     UTF8_OUTPUT + "Get-CimInstance Win32_Process | ForEach-Object "
                     "{ \"$($_.ProcessId)`t$($_.ParentProcessId)`t$($_.ExecutablePath)\" }"]
POSIX_PROCESSES = ["ps", "-axo", "pid=,ppid=,comm="]
CONSOLE_HOST = "conhost.exe"  # Windows が、コンソールのプログラムにいつも付けるプロセス
DESKTOP_MARKERS = ("\\windowsapps\\claude_", "\\anthropicclaude\\", "/claude.app/")


class Proc(NamedTuple):
    """プロセス1つ。exe は実行ファイルのパス(読めなければ空)。"""
    ppid: int
    exe: str


def parse_processes(text: str) -> dict[int, Proc]:
    """`pid`・`ppid`・実行ファイルを、Windows はタブ、ps は空白で区切った行から、{pid: Proc} を作る。読めない行は飛ばす。"""
    procs: dict[int, Proc] = {}
    for line in text.splitlines():
        parts = [*(line.split("\t") if "\t" in line else line.split(None, 2)), ""]  # 実行ファイルを読めない行は、空にする
        try:
            procs[int(parts[0])] = Proc(int(parts[1]), parts[2].strip())
        except (ValueError, IndexError):
            continue
    return procs


def exe_name(exe: str) -> str:
    return exe.replace("\\", "/").rsplit("/", 1)[-1].lower()


def is_vscode(proc: Proc | None) -> bool:
    name = exe_name(proc.exe) if proc else ""
    return name in ("code.exe", "code") or name.startswith("code helper")


def is_desktop(proc: Proc | None) -> bool:
    exe = proc.exe.lower() if proc else ""
    return any(marker in exe for marker in DESKTOP_MARKERS)


class Last(NamedTuple):
    """会話の記録の最後の会話の行。entrypoint は書いたアプリ、at は timestamp(ミリ秒)。"""
    entrypoint: str
    at: int


def last_conversation_line(lines: list[str]) -> Last | None:
    """行(後ろから見る)のうち、最後の会話の行(`type` が user か assistant)。読めなければ None。"""
    for line in reversed(lines):
        try:
            data = json.loads(line)
            if data["type"] in CONVERSATION_TYPES:
                at = datetime.fromisoformat(data["timestamp"])
                return Last(str(data.get("entrypoint", "")), int(at.timestamp() * 1000))
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return None


def read_last(session_id: str, projects: Path | None = None) -> Last | None:
    """会話の記録 `<projects>/*/<sessionId>.jsonl`(複数あれば最後に更新した1つ)の、最後の会話の行。無ければ None。"""
    if not SESSION_ID.match(session_id):
        return None
    root = projects if projects is not None else projects_dir()
    paths = glob.glob(os.path.join(glob.escape(str(root)), "*", f"{session_id}.jsonl"))
    if not paths:
        return None
    path = max(paths, key=os.path.getmtime)
    with open(path, "rb") as f:
        size = f.seek(0, os.SEEK_END)
        f.seek(max(0, size - TAIL_BYTES))
        tail = f.read().decode("utf-8", "replace").splitlines()
    return last_conversation_line(tail[1:] if size > TAIL_BYTES else tail)  # 後ろから切ったときの先頭は、途中の行


def choose_pids(rows: list[dict], procs: dict[int, Proc], last_of: Callable[[str], Last | None]) -> list[int]:
    """止めるプロセスの pid。同じ sessionId に VS Code 側の行があり、記録の最後を VS Code が書いていて、
    デスクトップアプリ側の行が idle で、その最後の行より前に始まり、(conhost.exe を除いて)子のプロセスを持たないもの。(R1-2・ADR 0205-5)"""
    parents = {proc.ppid for proc in procs.values() if exe_name(proc.exe) != CONSOLE_HOST}  # コンソールの付き物は、作業ではない
    by_session: dict[str, list[dict]] = {}
    for row in rows:
        if isinstance(row, dict) and isinstance(row.get("sessionId"), str) and isinstance(row.get("pid"), int):
            by_session.setdefault(row["sessionId"], []).append(row)
    chosen = []
    for session_id, group in by_session.items():
        if not any(is_vscode(procs.get(procs.get(r["pid"], Proc(0, "")).ppid)) for r in group):
            continue
        last = last_of(session_id)
        if last is None or last.entrypoint != VSCODE_ENTRYPOINT:
            continue
        for row in group:
            pid, started = row["pid"], row.get("startedAt")
            proc = procs.get(pid)
            if (proc is None or not is_desktop(procs.get(proc.ppid)) or row.get("status") != "idle"
                    or not isinstance(started, int) or started >= last.at or pid in parents):
                continue
            chosen.append(pid)
    return chosen


def stop_process(pid: int) -> bool:
    """pid のプロセスだけを止める(子は止めない)。止められなければ False。"""
    try:
        os.kill(pid, signal.SIGTERM)  # Windows では、このプロセスを終わらせる
    except OSError:
        return False
    return True


def release(run=run_claude, run_command=run_command, last_of=read_last, stop=stop_process,
            own_pid: int | None = None) -> list[int]:
    """止めた pid。読めない(`claude agents --json`・プロセスの一覧・記録)ときは、何も止めずに空。"""
    try:
        rows = fetch_agents(run)
        procs = parse_processes(run_command(WINDOWS_PROCESSES if os.name == "nt" else POSIX_PROCESSES))
        own = own_pid if own_pid is not None else os.getpid()
        pids = [pid for pid in choose_pids(rows, procs, last_of) if pid != own]
    except (AgentsError, *SHAPE_ERRORS):
        return []
    return [pid for pid in pids if stop(pid)]


def main(argv: list[str]) -> int:
    if len(argv) > 1:
        print("使い方: python release_desktop_process.py", file=sys.stderr)
        return 2
    return emit(release, ())


if __name__ == "__main__":
    sys.exit(main(sys.argv))
