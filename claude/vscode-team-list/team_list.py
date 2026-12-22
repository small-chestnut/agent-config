"""VS Code の左に出すチームの一覧(描くツリー)と、会話のタブの名前から作業フォルダを引く辞書を、JSON にして標準出力に出す。

使い方: python team_list.py [<VS Code で開いた1つ目のフォルダ>]
`claude agents --json` を読み、デスクトップアプリの左の一覧と同じに、SE を「ピン留め済み」に、
ほかをリポジトリごとの PL の下に並べる。今のアカウントの会話だけを出す。仕様は docs/specs/team_list.py.md。(ADR 0200-2・0201-2・0201-3・0204-1)
"""
import glob
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

from account import SESSION_ID, label, read_account, read_owner
from desktop_sessions import NO_DESKTOP, Desktop, read_desktop
from emit_json import emit

TEAM_NAME = re.compile(r"^(?P<task>.+) (?P<role>SE|PG|QA)$")
STATUS_LINE = re.compile(r"^\s*(?:-\s*)?ステータス:\s*(.*)$")
WAITING_LINE = re.compile(r"^\s*(?:-\s*)?利用者待ち:\s*(.*)$")
LINK = re.compile(r"\[[^\]]*\]\([^)]*\)")
SEPARATORS = re.compile(r"[\\/]")
TIMEOUT_SECONDS = 30
MAX_ARGV_LENGTH = 2  # スクリプト名と、VS Code で開いたフォルダ
TAB_TITLE_LIMIT = 25  # Claude Code の会話のタブの名前は、これを超えると先頭の24文字に「…」が付く
PINNED_ID = "pinned"
PINNED_LABEL = "ピン留め済み"
WAITING_IN_PL_NAME = "利用者待ち"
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


def repo_key(parts: list[str]) -> str:
    return "/".join(normalize(p) for p in parts)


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


def tab_title(name: str) -> str:
    """会話のタブに出る名前。26文字以上は、先頭の24文字に「…」を付ける。(ADR 0201-2)"""
    return name if len(name) <= TAB_TITLE_LIMIT else name[:TAB_TITLE_LIMIT - 1] + "…"


def tab_folders(rows: list[dict]) -> dict[str, str | None]:
    """会話のタブの名前 → その会話の cwd。同じ名前に違う cwd の行が2つ以上あれば None。名前の無い行は入れない。(ADR 0201-2)"""
    folders: dict[str, str | None] = {}
    for raw in rows:
        if not raw["name"]:
            continue
        title = tab_title(raw["name"])
        if title not in folders:
            folders[title] = raw["cwd"]
        elif folders[title] is not None and repo_key(path_parts(folders[title])) != repo_key(path_parts(raw["cwd"])):
            folders[title] = None
    return folders


def dot_of(raw: dict, waiting: bool) -> str | None:
    """点の印。利用者を待っているなら orange、動いている(busy)なら gray、待っている(idle)なら idle、ほかは None。(ADR 0201-3)"""
    if waiting:
        return "orange"
    return {"busy": "gray", "idle": "idle"}.get(to_state(raw))


def no_updated(session_id: str) -> int | None:
    return None


def no_owner(session_id: str) -> tuple[str, str] | None:
    return None


def is_other_account(raw, desktop: Desktop, owner, account) -> bool:
    """`claude agents --json` の行が、今のアカウントでない会話か。(ADR 0204-1)
    1. 今のアカウントのフォルダの会話の cli なら、今のアカウント。2. ほかのフォルダの保存ファイルにある id なら、ほかのアカウント。
    3. 会話の記録の持ち主が今のアカウントと違えば、ほかのアカウント。4. ほかは、今のアカウント(分からない会話は出す)。"""
    session_id = raw.get("sessionId") if isinstance(raw, dict) else None
    if not isinstance(session_id, str) or session_id in {r.cli for r in desktop.records}:
        return False
    if session_id in desktop.others:
        return True
    found = owner(session_id)
    return found is not None and found != (account.uuid, account.org)


def is_empty_session(raw: dict, updated_at: int | None) -> bool:
    """開けなかったときに Claude Code の拡張機能が作った空の会話か。会話の記録が無く、名前が
    「<cwd の最後のフォルダ名>-<16進数2桁>」。--name で名前を付けて始めたばかりのセッションは、これではない。(ADR 0201-6)"""
    folder = path_parts(raw["cwd"])[-1]
    return updated_at is None and re.fullmatch(re.escape(folder) + r"-[0-9a-f]{2}", raw["name"]) is not None


def node(id_: str, label: str, children: list, expand: str | None = None, *,
         description: str = "", tooltip: str = "", session_id: str | None = None,
         dot: str | None = None, updated_at: int | None = None, repo: str | None = None,
         openable: bool = True) -> dict:
    """描くツリーのノード。expand を省くと、子があれば collapsed、無ければ none。repo は、会話の行のリポジトリのパス。
    openable は、押して会話を開けるか(消した後にまだ話しかけていない会話は偽。ADR 0203-1)。"""
    if expand is None:
        expand = "collapsed" if children else "none"
    return {"id": id_, "label": label, "description": description, "tooltip": tooltip,
            "sessionId": session_id, "dot": dot, "updatedAt": updated_at, "repo": repo,
            "openable": openable, "expand": expand, "children": children}


def row_node(raw: dict, children: list, expand: str | None = None, *, description: str = "",
             waiting: str = "", dot: str | None = None, updated_at: int | None = None,
             repo: str | None = None) -> dict:
    """会話の行のノード。ツールチップは、名前と、利用者待ちの文と、バックグラウンドの注意。"""
    lines = [raw["name"]]
    if waiting:
        lines.append(f"利用者待ち: {waiting}")
    if raw.get("kind") == "background":
        lines.append(BACKGROUND_TIP)
    return node(raw["sessionId"], raw["name"] or raw["sessionId"][:8], children, expand,
                description=description, tooltip="\n".join(lines), session_id=raw["sessionId"],
                dot=dot, updated_at=updated_at, repo=repo, openable=raw.get("openable", True))


def stopped_rows(records, raws: list) -> list[dict]:
    """デスクトップアプリの保存ファイルの会話のうち、claude agents --json に無いものを、会話の行にする。
    まだ話しかけていない会話(cli が None)は、sessionId を `desktop:<保存ファイルの id>` にし、openable を偽にする。(ADR 0203-1)"""
    live = set(session_ids(raws))
    return [{"sessionId": rec.cli or f"desktop:{rec.id}", "cwd": rec.cwd, "name": rec.title, "kind": "interactive",
             "status": "idle", "openable": rec.cli is not None}
            for rec in records if rec.cli not in live]


def prepare(raws: list) -> list[dict]:
    """使える行(cwd と sessionId のある行)だけにし、名前を文字列にして、同じ sessionId の行を1つにする。"""
    usable = [{**r, "name": r.get("name") or ""} for r in raws
              if isinstance(r, dict) and isinstance(r.get("sessionId"), str) and isinstance(r.get("cwd"), str)]
    return dedupe(usable)


def group_repos(rows: list[dict]) -> dict[str, dict]:
    """行を、リポジトリごと(キーは repo_key)に、PL・チームの一員(タスクごと)・ほかの会話に分ける。(ADR 0200-2)"""
    repos: dict[str, dict] = {}
    for raw in rows:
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


class Tree:
    """会話の行のノードを作る。updated は、sessionId → 会話の記録の最終更新時刻。"""

    def __init__(self, read_ticket, updated: dict[str, int | None]):
        self.read_ticket = read_ticket
        self.updated = updated

    def row(self, raw: dict, repo: dict, children: list, expand: str | None = None, *, description: str = "",
            waiting: str = "", is_waiting: bool = False) -> dict:
        return row_node(raw, children, expand, description=description, waiting=waiting,
                        dot=dot_of(raw, is_waiting), updated_at=self.updated[raw["sessionId"]], repo=repo["path"])

    def tickets(self, repo: dict) -> dict[str, str]:
        """リポジトリのタスクごとの、チケットの利用者待ち(無ければ空)。"""
        waiting = {}
        for name, task in repo["tasks"].items():
            se = task["se"]
            waiting[name] = self.read_ticket(name, se["cwd"] if se else repo["path"])[1]
        return waiting

    def pinned(self, repos: dict[str, dict], waiting: dict[str, dict[str, str]]) -> list[dict]:
        """全部のリポジトリの SE の行を、タスクの名前の順に。説明は、PL が1つなら「<PL の名前> の下」。(ADR 0201-3)"""
        found = [(name, key, task["se"]) for key, repo in repos.items() for name, task in repo["tasks"].items()
                 if task["se"]]
        rows = []
        for name, key, se in sorted(found, key=lambda f: (f[0], f[1])):
            pls = repos[key]["pl"]
            tip = waiting[key][name]
            rows.append(self.row(se, repos[key], [], description=f"{pls[0]['name']} の下" if len(pls) == 1 else "",
                                 waiting=tip, is_waiting=bool(tip)))
        return rows

    def repo(self, key: str, repo: dict, waiting: dict[str, str]) -> dict | None:
        """リポジトリの見出し。PL が1つなら PL の下に、0か2つ以上なら PL と並べて、PG・QA(タスクの名前の順)とほかの会話を置く。
        出す行が無ければ None。(ADR 0201-3)"""
        below = [self.row(m, repo, []) for name in sorted(repo["tasks"]) for m in repo["tasks"][name]["members"]]
        below += [self.row(raw, repo, []) for raw in repo["others"]]
        pls = repo["pl"]

        def pl_row(raw, kids):
            return self.row(raw, repo, kids, "expanded" if kids else "none", is_waiting=WAITING_IN_PL_NAME in raw["name"])

        children = [pl_row(pls[0], below)] if len(pls) == 1 else [pl_row(raw, []) for raw in pls] + below
        return node(f"repo:{key}", repo["parts"][-1], children, "expanded") if children else None


def build_tree(raws: list, folder: str, read_ticket, read_updated=no_updated, desktop=NO_DESKTOP,
               owner=no_owner, account=None) -> dict:
    """claude agents --json の行から、描くツリーと、会話のタブの名前から cwd を引く辞書と、今のアカウントの表示
    {"nodes": [...], "tabs": {...}, "account": "..."} を作る。(ADR 0201-2・0201-3・0201-6・0204-1)
    開けなかったときに作られた空の会話の行は、出さない。リポジトリの見出しは、そのリポジトリの会話の updatedAt の最も新しいものが新しい順(無ければ後ろ、同じなら名前の順)。folder は、VS Code で開いた1つ目のフォルダ(無ければ空)で、順には使わない。
    read_ticket(task, base) は、チケットを探すフォルダ base(SE の cwd、無ければリポジトリのパス)から、
    (ステータス, 利用者待ち) を返す。read_updated(sessionId) は、会話の記録の最終更新時刻(ミリ秒。無ければ None)。
    desktop は、デスクトップアプリの保存ファイルの会話(records)と、ほかのアカウントの会話の id(others)で、records のうち動いていないものを足す。
    account が None でなければ、owner(sessionId)(会話の記録の持ち主 (accountUuid, organizationUuid)。分からなければ None)と desktop で、
    ほかのアカウントの行を捨てる。desktop の hidden(今のアカウントの、デスクトップアプリの左の一覧に出ていない会話の id)の行は、
    ツリーに出さず、tabs にだけ、同じ名前の行がツリーに無ければ入れる。(ADR 0208-1)"""
    if account is not None:
        raws = [r for r in raws if not is_other_account(r, desktop, owner, account)]
    usable = prepare(raws)
    hidden = [r for r in usable if r["sessionId"] in desktop.hidden]
    shown = [r for r in usable if r["sessionId"] not in desktop.hidden]
    prepared = prepare([*shown, *stopped_rows(desktop.records, raws)])
    updated = {raw["sessionId"]: read_updated(raw["sessionId"]) for raw in prepared}
    rows = [raw for raw in prepared if not is_empty_session(raw, updated[raw["sessionId"]])]
    repos = group_repos(rows)
    tree = Tree(read_ticket, updated)
    waiting = {key: tree.tickets(repo) for key, repo in repos.items()}
    newest = {}
    for raw in rows:
        key = repo_key(repo_parts(raw["cwd"]))
        newest[key] = max(newest.get(key, -1), updated[raw["sessionId"]] or -1)
    nodes = []
    pinned = tree.pinned(repos, waiting)
    if pinned:
        nodes.append(node(PINNED_ID, PINNED_LABEL, pinned, "expanded"))
    for key in sorted(repos, key=lambda k: (-newest[k], repos[k]["parts"][-1].lower(), k)):
        heading = tree.repo(key, repos[key], waiting[key])
        if heading:
            nodes.append(heading)
    return {"nodes": nodes, "tabs": {**tab_folders(hidden), **tab_folders(rows)}, "account": label(account)}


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


def projects_dir() -> Path:
    """会話の記録のフォルダ。環境変数 CLAUDE_CONFIG_DIR があればその下の、無ければ `~/.claude` の下の projects。"""
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(config) if config else Path.home() / ".claude") / "projects"


def read_updated(session_id: str, projects: Path | None = None) -> int | None:
    """会話の記録 `<projects>/*/<sessionId>.jsonl` の最終更新時刻(ミリ秒)。無い・sessionId に記号があれば None。
    projects は、省くと projects_dir()。(ADR 0201-3・0201-6)"""
    if not SESSION_ID.match(session_id):
        return None
    root = projects if projects is not None else projects_dir()
    times = []
    for path in glob.glob(os.path.join(glob.escape(str(root)), "*", f"{session_id}.jsonl")):
        try:
            times.append(os.stat(path).st_mtime_ns // 1_000_000)
        except OSError:
            pass
    return max(times) if times else None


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


def session_ids(raws: list[dict]) -> list[str]:
    return [r["sessionId"] for r in raws if isinstance(r, dict) and isinstance(r.get("sessionId"), str)]


def main(argv: list[str], run=run_claude, desktop=read_desktop, get_account=read_account) -> int:
    if len(argv) > MAX_ARGV_LENGTH:
        print("使い方: python team_list.py [<VS Code で開いた1つ目のフォルダ>]", file=sys.stderr)
        return 2
    folder = argv[1] if len(argv) == MAX_ARGV_LENGTH else ""

    def compute() -> dict:
        raws = fetch_agents(run)
        account = get_account()
        projects = projects_dir()
        return build_tree(raws, folder, read_ticket, read_updated, desktop(session_ids(raws), account),
                          lambda session_id: read_owner(session_id, projects), account)

    return emit(compute, (AgentsError,))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
