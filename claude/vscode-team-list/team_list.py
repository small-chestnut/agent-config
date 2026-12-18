"""VS Code の左に出すチームの一覧の元になる JSON を、標準出力に出す。

使い方: python team_list.py <VS Code で開いた1つ目のフォルダ>
`claude agents --json` を読み、名前でチームに分ける。仕様は docs/specs/team_list.py.md。(ADR 0200-1)
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

TEAM_NAME = re.compile(r"^(?P<task>.+) (?P<role>SE|PG|QA)$")
STATUS_LINE = re.compile(r"^\s*(?:-\s*)?ステータス:\s*(.*)$")
WAITING_LINE = re.compile(r"^\s*(?:-\s*)?利用者待ち:\s*(.*)$")
LINK = re.compile(r"\[[^\]]*\]\([^)]*\)")
TIMEOUT_SECONDS = 30
ARGV_LENGTH = 2  # スクリプト名と、VS Code で開いたフォルダ


class AgentsError(Exception):
    """`claude agents --json` を読めなかった。メッセージは、一覧に出す1行の理由。"""


# ---- 業務の規則(ファイルにも claude にも触らない) ----

def is_under(cwd: str, folder: str) -> bool:
    """cwd が folder か、その下か。パスは正規化して比べ、Windows では大文字と小文字を区別しない。"""
    base = os.path.normcase(os.path.normpath(folder))
    target = os.path.normcase(os.path.normpath(cwd))
    return target == base or target.startswith(base.rstrip(os.sep) + os.sep)


def to_row(raw: dict, role: str) -> dict:
    return {"name": raw["name"], "role": role, "sessionId": raw["sessionId"],
            "kind": raw.get("kind", ""), "state": raw.get("status") or raw.get("state") or ""}


def dedupe(raws: list[dict]) -> list[dict]:
    """同じ sessionId の行が複数あれば、interactive の行を残す(無ければ最初の行)。順は最初に出た順。"""
    chosen: dict[str, dict] = {}
    for raw in raws:
        kept = chosen.get(raw["sessionId"])
        if kept is None or (kept.get("kind") != "interactive" and raw.get("kind") == "interactive"):
            chosen[raw["sessionId"]] = raw
    return list(chosen.values())


def waiting_text(value: str) -> str:
    """「利用者待ち: 」の値から、リンクを除く。「なし」なら空。"""
    text = " ".join(LINK.sub("", value).split())
    return "" if text == "なし" else text


def build_teams(raws: list[dict], folder: str, read_ticket) -> dict:
    """claude agents --json の行から、チームの一覧を作る。
    read_ticket(task, base) は、チケットを探すフォルダ base(SE の cwd、無ければ None)から、(ステータス, 利用者待ち) を返す。"""
    usable = [r for r in raws if isinstance(r, dict) and isinstance(r.get("sessionId"), str)
              and isinstance(r.get("cwd"), str) and is_under(r["cwd"], folder)]
    pl, others = [], []
    tasks: dict[str, dict] = {}
    for raw in dedupe([{**r, "name": r.get("name") or ""} for r in usable]):
        match = TEAM_NAME.match(raw["name"])
        if not match:
            if "PL" in raw["name"]:
                pl.append(to_row(raw, "PL"))
            else:
                others.append(to_row(raw, ""))
            continue
        team = tasks.setdefault(match["task"], {"se": None, "se_cwd": None, "members": []})
        if match["role"] == "SE" and team["se"] is None:
            team["se"], team["se_cwd"] = to_row(raw, "SE"), raw["cwd"]
        else:
            team["members"].append(to_row(raw, match["role"]))
    teams = []
    for task in sorted(tasks):
        status, waiting = read_ticket(task, tasks[task]["se_cwd"])
        teams.append({"task": task, "status": status, "waiting": waiting,
                      "se": tasks[task]["se"], "members": tasks[task]["members"]})
    return {"pl": pl, "others": others, "teams": teams}


# ---- ファイルと claude への入出力 ----

def find_ticket(task: str, base: Path) -> Path | None:
    """base の下の docs/tasks/<task>.md、無ければ docs/tasks/????-<task>.md に1つだけ合うファイル。"""
    if "/" in task or "\\" in task:
        return None
    tasks = base / "docs" / "tasks"
    exact = tasks / f"{task}.md"
    if exact.is_file():
        return exact
    found = glob.glob(os.path.join(glob.escape(str(tasks)), f"????-{glob.escape(task)}.md"))
    return Path(found[0]) if len(found) == 1 else None


def read_ticket_lines(path: Path) -> tuple[str, str]:
    """チケットの「ステータス: 」と「利用者待ち: 」の行の値。無い・読めなければ空。"""
    status = waiting = ""
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return "", ""
    for line in lines:
        if not status and (m := STATUS_LINE.match(line)):
            status = m[1].strip()
        elif not waiting and (m := WAITING_LINE.match(line)):
            waiting = waiting_text(m[1])
    return status, waiting


def ticket_reader(folder: str):
    """チケットを、SE の cwd の下、SE が無ければ folder の下で探して読む関数。"""
    def read(task: str, se_cwd: str | None) -> tuple[str, str]:
        path = find_ticket(task, Path(se_cwd or folder))
        return read_ticket_lines(path) if path else ("", "")
    return read


def run_claude(args: list[str]) -> tuple[int, str, str]:
    """claude を動かして、(終了コード, 標準出力, 標準エラー) を返す。動かせなければ AgentsError。"""
    exe = shutil.which("claude")
    if exe is None:
        raise AgentsError("claude が見つかりません")
    try:
        done = subprocess.run([exe, *args], capture_output=True, check=False, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as e:
        raise AgentsError(f"claude が {TIMEOUT_SECONDS} 秒で終わりませんでした") from e
    except OSError as e:
        raise AgentsError(f"claude を動かせません: {e}") from e
    return (done.returncode, done.stdout.decode("utf-8-sig", "replace"),
            done.stderr.decode("utf-8", "replace"))


def fetch_agents(run=run_claude) -> list[dict]:
    """claude agents --json の行。読めなければ AgentsError。"""
    code, out, err = run(["agents", "--json"])
    if code != 0:
        lines = err.strip().splitlines()
        raise AgentsError(f"claude agents --json が失敗しました(終了コード {code}): {lines[0] if lines else ''}")
    try:
        data = json.loads(out)
    except ValueError as e:
        raise AgentsError("claude agents --json の出力を JSON として読めません") from e
    if not isinstance(data, list):
        raise AgentsError("claude agents --json の出力が配列ではありません")
    return data


def main(argv: list[str], run=run_claude) -> int:
    if len(argv) != ARGV_LENGTH:
        print("使い方: python team_list.py <VS Code で開いた1つ目のフォルダ>", file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    folder = argv[1]
    try:
        result = build_teams(fetch_agents(run), folder, ticket_reader(folder))
    except AgentsError as e:
        result = {"error": " ".join(str(e).split())}
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
