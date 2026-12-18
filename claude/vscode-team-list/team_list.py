"""VS Code の左に出すチームの一覧(描くツリー)を JSON にして、標準出力に出す。

使い方: python team_list.py [<VS Code で開いた1つ目のフォルダ>]
`claude agents --json` を読み、リポジトリごとの PL の下に SE、SE の下に PG・QA を畳んだ並びにする。
仕様は docs/specs/team_list.py.md。(ADR 0200-2)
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
SEPARATORS = re.compile(r"[\\/]")
TIMEOUT_SECONDS = 30
MAX_ARGV_LENGTH = 2  # スクリプト名と、VS Code で開いたフォルダ
STATE_LABEL = {"idle": "待機中", "busy": "動作中"}
BACKGROUND_TIP = "バックグラウンドで動いています。PL が止めるまで、会話の画面からは送れません"


class AgentsError(Exception):
    """`claude agents --json` を読めなかった。メッセージは、一覧に出す1行の理由。"""


# ---- 業務の規則(ファイルにも claude にも触らない) ----

def normalize(part: str) -> str:
    """パスの1要素を比べる形にする。Windows では大文字と小文字を区別しない。"""
    return part.lower() if os.name == "nt" else part


def path_parts(path: str) -> list[str]:
    """パスを、`\\` と `/` のどちらでも区切った要素の並びにする(終わりの空の要素は除く)。"""
    parts = SEPARATORS.split(path)
    while len(parts) > 1 and parts[-1] == "":
        parts.pop()
    return parts


def repo_parts(cwd: str) -> list[str]:
    """cwd のリポジトリのパスの要素。続いた .claude・worktrees があれば、その前まで、無ければ cwd そのもの。"""
    parts = path_parts(cwd)
    for i in range(1, len(parts) - 1):
        if (normalize(parts[i]), normalize(parts[i + 1])) == (".claude", "worktrees"):
            return parts[:i]
    return parts


def follow_folder(cwd: str) -> str | None:
    """書き換えを追うチームのフォルダ。cwd が worktree(続いた .claude・worktrees の下)でなければ、None。
    リポジトリのフォルダそのものは、ほかのチームの書き換えと分けられない。(ADR 0201-1)"""
    return cwd if len(repo_parts(cwd)) < len(path_parts(cwd)) else None


def repo_key(parts: list[str]) -> str:
    return "/".join(normalize(p) for p in parts)


def contains(repo: list[str], folder: str) -> bool:
    """folder が、リポジトリのパスかその下か。"""
    inside = path_parts(folder)[:len(repo)]
    return len(inside) == len(repo) and repo_key(inside) == repo_key(repo)


def to_state(raw: dict) -> str:
    return raw.get("status") or raw.get("state") or ""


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


def node(id_: str, label: str, children: list, expand: str | None = None, *,
         description: str = "", tooltip: str = "", session_id: str | None = None,
         follow: str | None = None) -> dict:
    """描くツリーのノード。expand を省くと、子があれば collapsed、無ければ none。"""
    if expand is None:
        expand = "collapsed" if children else "none"
    return {"id": id_, "label": label, "description": description, "tooltip": tooltip,
            "sessionId": session_id, "expand": expand, "children": children, "follow": follow}


def row_node(raw: dict, children: list, expand: str | None = None, *, description: str = "",
             waiting: str = "", follow: str | None = None) -> dict:
    """会話の行のノード。ツールチップは、名前と、利用者待ちの文と、バックグラウンドの注意。"""
    lines = [raw["name"]]
    if waiting:
        lines.append(f"利用者待ち: {waiting}")
    if raw.get("kind") == "background":
        lines.append(BACKGROUND_TIP)
    return node(raw["sessionId"], raw["name"] or raw["sessionId"][:8], children, expand,
                description=description, tooltip="\n".join(lines), session_id=raw["sessionId"], follow=follow)


def group_repos(raws: list[dict]) -> dict[str, dict]:
    """行を、リポジトリごと(キーは repo_key)に、PL・チームの一員(タスクごと)・ほかの会話に分ける。(ADR 0200-2)"""
    repos: dict[str, dict] = {}
    for raw in dedupe([{**r, "name": r.get("name") or ""} for r in raws]):
        parts = repo_parts(raw["cwd"])
        repo = repos.setdefault(repo_key(parts), {
            "parts": parts, "path": ("\\" if "\\" in raw["cwd"] else "/").join(parts),
            "pl": [], "tasks": {}, "others": []})
        match = TEAM_NAME.match(raw["name"])
        if match:
            task = repo["tasks"].setdefault(match["task"], {"se": None, "members": []})
            if match["role"] == "SE" and task["se"] is None:
                task["se"] = raw
            else:
                task["members"].append(raw)
        elif "PL" in raw["name"]:
            repo["pl"].append(raw)
        else:
            repo["others"].append(raw)
    return repos


def task_nodes(key: str, repo: dict, read_ticket) -> tuple[list[dict], int]:
    """リポジトリのタスクごとのノードと、利用者待ちのあるタスクの数。タスクの名前の順。(ADR 0200-2)
    チームのノード(SE の行と、SE の無いタスクの見出し)は、追うフォルダ follow を持つ。(ADR 0201-1)"""
    nodes, waiting_count = [], 0
    for name in sorted(repo["tasks"]):
        task = repo["tasks"][name]
        se = task["se"]
        status, waiting = read_ticket(name, se["cwd"] if se else repo["path"])
        waiting_count += bool(waiting)
        members = [row_node(m, []) for m in task["members"]]
        if se:
            description = "利用者待ち" if waiting else status
            nodes.append(row_node(se, members, description=description, waiting=waiting,
                                  follow=follow_folder(se["cwd"])))
        else:
            nodes.append(node(f"task:{key}:{name}", name, members, "collapsed",
                              follow=follow_folder(task["members"][0]["cwd"])))
    return nodes, waiting_count


def others_node(id_: str, raws: list[dict]) -> dict:
    return node(id_, f"ほかの会話({len(raws)})", [row_node(r, []) for r in raws], "collapsed")


def repo_node(key: str, repo: dict, current: bool, read_ticket) -> dict:
    """PL かチームの一員のあるリポジトリのノード。PL が1つなら PL の行、0か2つ以上ならリポジトリの名前の見出し。(ADR 0200-2)"""
    tasks, waiting_count = task_nodes(key, repo, read_ticket)
    children = list(tasks)
    if repo["others"]:
        children.append(others_node(f"others:{key}", repo["others"]))
    expand = "expanded" if current else "collapsed"
    suffix = f" · 利用者待ち {waiting_count}" if waiting_count else ""

    def pl_row(raw, kids):
        state = to_state(raw)
        return row_node(raw, kids, expand if kids else "none", description=STATE_LABEL.get(state, state) + suffix)

    if len(repo["pl"]) == 1:
        return pl_row(repo["pl"][0], children)
    pl_rows = [pl_row(raw, []) for raw in repo["pl"]]
    return node(f"repo:{key}", repo["parts"][-1], pl_rows + children, expand)


def build_tree(raws: list[dict], folder: str, read_ticket) -> dict:
    """claude agents --json の行から、描くツリー {"nodes": [...]} を作る。(ADR 0200-2)
    folder は、VS Code で開いた1つ目のフォルダ(無ければ空)。それを含むリポジトリを先に出し、開いた状態にする。
    read_ticket(task, base) は、チケットを探すフォルダ base(SE の cwd、無ければリポジトリのパス)から、
    (ステータス, 利用者待ち) を返す。"""
    usable = [r for r in raws if isinstance(r, dict) and isinstance(r.get("sessionId"), str)
              and isinstance(r.get("cwd"), str)]
    repos = group_repos(usable)
    current = {key for key, repo in repos.items() if folder and contains(repo["parts"], folder)}
    main_keys = sorted((k for k, r in repos.items() if r["pl"] or r["tasks"]),
                       key=lambda k: (k not in current, repos[k]["parts"][-1], k))
    nodes = [repo_node(k, repos[k], k in current, read_ticket) for k in main_keys]
    rest = [raw for k in sorted(repos, key=lambda k: (repos[k]["parts"][-1], k))
            if k not in main_keys for raw in repos[k]["others"]]
    if rest:
        nodes.append(others_node("others", rest))
    return {"nodes": nodes}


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


def read_ticket(task: str, base: str) -> tuple[str, str]:
    """base(SE の cwd かリポジトリのパス)の下のチケットから、(ステータス, 利用者待ち) を読む。"""
    path = find_ticket(task, Path(base))
    return read_ticket_lines(path) if path else ("", "")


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
    if len(argv) > MAX_ARGV_LENGTH:
        print("使い方: python team_list.py [<VS Code で開いた1つ目のフォルダ>]", file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    folder = argv[1] if len(argv) == MAX_ARGV_LENGTH else ""
    try:
        result = build_tree(fetch_agents(run), folder, read_ticket)
    except AgentsError as e:
        result = {"error": " ".join(str(e).split())}
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
