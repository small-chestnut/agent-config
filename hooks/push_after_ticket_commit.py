"""チケットの md をコミットした直後に、その作業ブランチを push する(Claude Code の PostToolUse フック。ADR 0071-1・0056-5・0122-1)。

Bash・PowerShell で `git commit` を走らせた後に動く。コマンドの区切り方・トークンの読み方は git_command_args.py に任せる。
HEAD を見る作業ツリーの候補は、入力の cwd と、cwd から、最後の `git commit` より前のフォルダを移るコマンドの行き先を
書いた順にたどったフォルダ(行き先の無いコマンドがあれば作らない)。`git commit` の大域オプション -C は、どちらにもたどる。
候補のうち HEAD のコミットの日時が新しい方を見る(同じなら cwd。HEAD を読めない候補は除く)。
チケットは、HEAD のコミットで足した・直した・消した .md のうち、HEAD かその親での冒頭5行に「ステータス: 」で始まる行があるもの。
チケットが無い・リモートが無い・HEAD がブランチに居ないときは何もしない。
リモートは origin、無ければ `git remote` の1行目。上流があれば `git push --porcelain`、無ければ `git push --porcelain -u <リモート> HEAD`。
push でリモートの ref を足すか動かしたときだけ「push した」と、送るものが無かったときは push しなかったと、additionalContext で Claude に通知し、exit 0 で終わる。
"""
import os
import subprocess
import sys
from pathlib import Path

from git_command_args import (
    FOLDER_COMMANDS,
    git_args,
    git_folder,
    split_commands,
    tokens_of,
)
from hook_event import read_event, write_post_tool_use_context

STATUS_PREFIX = "ステータス: "
HEAD_LINES = 5
NO_DESTINATION = ("popd", "pop-location")
PUSHED_FLAGS = " +*"  # git push --porcelain の ref の行の頭の1字のうち、足したか動かしたもの


def run_git(args: list[str], cwd: str) -> tuple[int, str]:
    """git を cwd で動かし、(終了コード, 標準出力と標準エラーを合わせた文字列) を返す。"""
    try:
        done = subprocess.run(["git", *args], cwd=cwd, capture_output=True,
                              encoding="utf-8", errors="replace", check=False)
    except OSError as e:
        return 1, str(e)
    return done.returncode, (done.stdout + done.stderr).strip()


def destination(tokens: list[str]) -> str | None:
    """フォルダを移るコマンドの行き先。トークンの2つ目から後で、`-` で始まらない最初のもの。"""
    return next((t for t in tokens[1:] if not t.startswith("-")), None)


def trail_of(segments: list[str], cwd: str, shell: str) -> str | None:
    """cwd から、フォルダを移るコマンドの行き先を書いた順にたどったフォルダ。行き先の無いコマンドがあれば None。"""
    folder = Path(cwd)
    for segment in segments:
        tokens = tokens_of(segment, shell=shell)
        if not tokens or tokens[0].lower() not in FOLDER_COMMANDS:
            continue
        step = None if tokens[0].lower() in NO_DESTINATION else destination(tokens)
        if step is None:
            return None
        folder = folder / step  # 絶対パスなら、/ は絶対パスの方を返す
    return str(folder)


def head_time(tree: str, git) -> int | None:
    code, out = git(["log", "-1", "--format=%ct"], tree)
    return int(out) if code == 0 and out.isdigit() else None


def work_tree(command: str, cwd: str, shell: str, git) -> str | None:
    """HEAD を見る作業ツリー。`git commit` を走らせないコマンドと、どの候補の HEAD も読めないときは None。"""
    segments = split_commands(command, shell=shell)
    commits = [i for i, s in enumerate(segments) if (git_args(s, shell=shell) or [None])[0] == "commit"]
    if not commits:
        return None
    last = commits[-1]
    candidates = [cwd]
    trail = trail_of(segments[:last], cwd, shell)
    if trail is not None:
        candidates.append(trail)
    candidates = [git_folder(segments[last], c, shell=shell) for c in candidates]
    newest, newest_time = None, None
    for tree in dict.fromkeys(candidates):
        time = head_time(tree, git)
        if time is not None and (newest_time is None or time > newest_time):
            newest, newest_time = tree, time
    return newest


def has_status_line(text: str) -> bool:
    return any(line.startswith(STATUS_PREFIX) for line in text.splitlines()[:HEAD_LINES])


# core.quotePath=false で、日本語のパスを八進数の引用の形にせず、そのまま読む。
def touches_ticket(tree: str, git) -> bool:
    code, out = git(["-c", "core.quotePath=false", "diff-tree", "-r", "--root", "--no-commit-id", "--name-status", "--no-renames", "HEAD"], tree)
    if code != 0:
        return False
    for line in out.splitlines():
        _status, _, path = line.partition("\t")
        if not path.endswith(".md"):
            continue
        for rev in ("HEAD", "HEAD~1"):
            code, text = git(["show", f"{rev}:{path}"], tree)
            if code == 0 and has_status_line(text):
                return True
    return False


def pick_remote(tree: str, git) -> str | None:
    code, out = git(["remote"], tree)
    remotes = out.splitlines() if code == 0 else []
    if not remotes:
        return None
    return "origin" if "origin" in remotes else remotes[0]


def push_message(event: dict, git=run_git) -> str | None:
    """通知するメッセージ。何もしないときは None。"""
    if event.get("tool_name") not in ("Bash", "PowerShell"):
        return None
    command = (event.get("tool_input") or {}).get("command") or ""
    tree = work_tree(command, event.get("cwd") or os.getcwd(), event["tool_name"], git)
    if tree is None:
        return None
    code, branch = git(["symbolic-ref", "--short", "-q", "HEAD"], tree)
    if code != 0 or not branch:
        return None
    if not touches_ticket(tree, git):
        return None
    remote = pick_remote(tree, git)
    if remote is None:
        return None
    code, _ = git(["rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"], tree)
    push_args = ["push", "--porcelain"] if code == 0 else ["push", "--porcelain", "-u", remote, "HEAD"]
    code, out = git(push_args, tree)
    if code == 0:
        if any(line[:1] in PUSHED_FLAGS and line[1:2] == "\t" for line in out.splitlines()):
            return f"チケットのコミットを {remote}/{branch} へ push した。"
        return f"チケットのコミットを push しなかった。{tree} の {branch} に、{remote}/{branch} へ送るコミットが無い。"
    return f"チケットのコミットの push に失敗した:\n{out}"


def main() -> int:
    event = read_event()
    if event is None:
        return 0
    message = push_message(event)
    if message is None:
        return 0
    write_post_tool_use_context(message)
    return 0


if __name__ == "__main__":
    sys.exit(main())
