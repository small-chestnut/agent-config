"""デスクトップアプリの保存ファイルから、プロセスの止まった会話を読む。team_list.py が使う。

動いているデスクトップアプリのユーザーデータのフォルダの下の `claude-code-sessions/*/*/local_*.json` を読む。
保存ファイルは公開された形式でなく、アプリの更新で変わりうるので、読めなければ何も足さない。
仕様は docs/specs/team_list.py.md。(ADR 0203-1・0204-1・0208-1)
"""
import glob
import json
import os
import re
import subprocess
from collections.abc import Callable
from pathlib import Path
from typing import NamedTuple

from account import Account

TIMEOUT_SECONDS = 30
SHAPE_ERRORS = (OSError, ValueError, KeyError, TypeError, AttributeError, subprocess.SubprocessError)
# 値は、引用符で囲まれていれば、その中。無ければ、次の引数(`--` か `/` で始まる)か行の終わりまで(`ps` は引数を引用符で囲まず、
# macOS の既定のフォルダ `Application Support` は空白を含む)。
USER_DATA_DIR = re.compile(r'--user-data-dir=(?:"([^"]*)"|([^\r\n]+?))(?=\s--|\s/|[\r\n]|$)')
# Windows PowerShell 5.1 は、出力をコンソールのコードページ(日本語の Windows は cp932)で書くので、UTF-8 に変えてから出す
UTF8_OUTPUT = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; "
WINDOWS_COMMAND = ["powershell", "-NoProfile", "-Command",
                   UTF8_OUTPUT + "(Get-CimInstance Win32_Process -Filter \"name='claude.exe'\").CommandLine"]
POSIX_COMMAND = ["ps", "-axo", "command="]


class Record(NamedTuple):
    """保存ファイル1つ分の会話。cli は、話しかけた会話の記録の sessionId(消した後にまだ話しかけていなければ None)。
    left は、会話を消す前の sessionId。"""
    id: str
    title: str
    cwd: str
    cli: str | None
    last: int
    left: frozenset[str] = frozenset()


class Store(NamedTuple):
    """保存ファイルのフォルダ `claude-code-sessions/<account>/<org>/` 1つ分。
    archived は、動いている会話の id のうち、アーカイブした会話の保存ファイルにあるもの。
    signed_in は、このフォルダのアプリが、このフォルダのアカウントと組織でログインしているか。"""
    account: str
    org: str
    records: list[Record]
    archived: frozenset[str] = frozenset()
    signed_in: bool = False


class Desktop(NamedTuple):
    """records は、今のアカウントの会話(アカウントを読めなければ全部のフォルダから選んだ会話)。
    others は、ほかのアカウントのフォルダの保存ファイルにある id。
    hidden は、今のアカウントのフォルダの保存ファイルにあるが、アプリの左の一覧に出ていない id。どちらも records の cli を含まない。"""
    records: list[Record]
    others: set[str]
    hidden: frozenset[str] = frozenset()


NO_DESKTOP = Desktop([], set())  # 何も読めなかったとき・読まないときの値(中身は書き換えない)


def run_command(args: list[str]) -> str:
    """args を動かして標準出力を返す。動かせない・30 秒で終わらなければ例外。"""
    done = subprocess.run(args, capture_output=True, check=False, timeout=TIMEOUT_SECONDS)
    return done.stdout.decode("utf-8", "replace")


def desktop_roots(run: Callable[[list[str]], str] = run_command) -> list[str]:
    """動いているデスクトップアプリのユーザーデータのフォルダ(重ねない)。動かせなければ空。"""
    try:
        text = run(WINDOWS_COMMAND if os.name == "nt" else POSIX_COMMAND)
    except (OSError, subprocess.SubprocessError):
        return []
    roots: list[str] = []
    for quoted, bare in USER_DATA_DIR.findall(text):
        root = quoted or bare
        if root and root not in roots:
            roots.append(root)
    return roots


def signed_in_account(root: str) -> tuple[str, str] | None:
    """root のアプリが最後にログインしたアカウントと組織。config.json を読めないか、どちらかが無ければ None。(ADR 0208-1)"""
    try:
        with open(os.path.join(root, "config.json"), encoding="utf-8") as f:
            data = json.load(f)
        account, org = data["lastKnownAccountUuid"], data["lastActiveOrgUuid"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if isinstance(account, str) and account and isinstance(org, str) and org:
        return account, org
    return None


def ids_of(data: dict) -> set[str]:
    """保存ファイルの中身にある、今の会話と、会話を消す前の sessionId の全部。形の違う所は除く。"""
    prior, left_at = data.get("priorCliSessionIds"), data.get("priorCliSessionLeftAt")
    ids = [data.get("cliSessionId"), *(prior if isinstance(prior, list) else []), *(left_at if isinstance(left_at, dict) else [])]
    return {i for i in ids if isinstance(i, str) and i}


def record_of(id_: str, data: dict) -> Record | None:
    """保存ファイルの中身から Record を作る。cwd が無ければ None。"""
    cwd = data.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        return None
    cli = data.get("cliSessionId")
    left = data.get("priorCliSessionLeftAt")
    if not isinstance(cli, str) or not cli or (isinstance(left, dict) and cli in left):
        cli = None
    title, last = data.get("title"), data.get("lastActivityAt")
    return Record(id_, title if isinstance(title, str) else "", cwd, cli,
                  last if isinstance(last, int) and not isinstance(last, bool) else 0, frozenset(ids_of(data) - {cli}))


def archived_ids(folder: str) -> set[str]:
    """フォルダの archived-sessions.idx にある local の id。無い・読めなければ空。"""
    try:
        with open(os.path.join(folder, "archived-sessions.idx"), encoding="utf-8") as f:
            ids = json.load(f)["archived"]
        return {i for i in ids if isinstance(i, str)}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def read_folder(folder: str) -> tuple[list[Record], list[str]]:
    """フォルダの、アーカイブしていない会話の Record と、アーカイブした会話の保存ファイルのパス。読めないファイルは飛ばす。"""
    archived = archived_ids(folder)
    records, archived_paths = [], []
    for path in sorted(glob.glob(os.path.join(glob.escape(folder), "local_*.json"))):
        id_ = os.path.basename(path)[:-len(".json")]
        if id_ in archived:
            archived_paths.append(path)
            continue
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if not isinstance(data, dict):
            continue
        if data.get("isArchived") is True:
            archived_paths.append(path)
        elif record := record_of(id_, data):
            records.append(record)
    return records, archived_paths


def find_archived(paths: list[str], wanted: set[str]) -> frozenset[str]:
    """アーカイブした会話の保存ファイル paths のどれかにある、wanted の id。読めないファイルは飛ばす。
    アーカイブした会話は多く、全部を JSON として読むと遅いので、wanted の id を含むファイルだけを JSON として読む。"""
    missing = {id_: id_.encode() for id_ in wanted}
    for path in paths:
        if not missing:
            break
        try:
            content = Path(path).read_bytes()
            if not any(id_ in content for id_ in missing.values()):
                continue
            data = json.loads(content)
        except (OSError, ValueError):
            continue
        for id_ in ids_of(data) if isinstance(data, dict) else ():
            missing.pop(id_, None)
    return frozenset(wanted - missing.keys())


def read_stores(roots: list[str], live_ids=frozenset()) -> list[Store]:
    """`<root>/claude-code-sessions/<account>/<org>/` のフォルダごとに、Store を返す。live_ids は、動いている会話の id。"""
    stores: list[Store] = []
    archived_paths: list[list[str]] = []
    for root in roots:
        signed_in = signed_in_account(root)
        pattern = os.path.join(glob.escape(root), "claude-code-sessions", "*", "*")
        for folder in sorted(glob.glob(pattern)):
            if os.path.isdir(folder):
                account, org = Path(folder).parent.name, Path(folder).name
                records, paths = read_folder(folder)
                stores.append(Store(account, org, records, signed_in=(account, org) == signed_in))
                archived_paths.append(paths)
    known = {id_ for store in stores for r in store.records for id_ in (r.cli, *r.left)}
    wanted = set(live_ids) - known
    return [store._replace(archived=find_archived(paths, wanted)) for store, paths in zip(stores, archived_paths, strict=True)]


def choose(stores: list[list[Record]], live_ids) -> list[Record]:
    """動いている会話を持つフォルダの Record の全部。そのフォルダが無ければ、last の最も大きい Record のあるフォルダ。(R1-3)"""
    live = [store for store in stores if any(r.cli in live_ids for r in store if r.cli)]
    if live:
        return [r for store in live for r in store]
    nonempty = [s for s in stores if s]
    return max(nonempty, key=lambda s: max(r.last for r in s)) if nonempty else []


def saved_ids(stores: list[Store]) -> set[str]:
    """stores の保存ファイルにある id の全部。"""
    return {id_ for s in stores for ids in (s.archived, *((r.cli, *r.left) for r in s.records)) for id_ in ids if id_}


def select_stores(stores: list[Store], account: Account | None, live_ids) -> Desktop:
    """今のアカウントのフォルダのうち、ログインしているアプリのもの(無ければ全部)に choose をかけたものを records にし、
    records の cli でない id を、今のアカウントのフォルダのものは hidden に、ほかのフォルダのものは others にする。
    account が None なら、全部のフォルダから同じに選び、others と hidden は空。(ADR 0204-1・0208-1)"""
    mine = [s for s in stores if account is None or (s.account, s.org) == (account.uuid, account.org)]
    records = choose([s.records for s in [s for s in mine if s.signed_in] or mine], live_ids)
    if account is None:
        return Desktop(records, set())
    shown = {r.cli for r in records}
    others = [s for s in stores if (s.account, s.org) != (account.uuid, account.org)]
    return Desktop(records, saved_ids(others) - shown, frozenset(saved_ids(mine) - shown))


def read_desktop(live_ids, account: Account | None, roots: Callable[[], list[str]] = desktop_roots) -> Desktop:
    """プロセスの止まった会話を含む、今のアカウントのデスクトップアプリの会話。どこで例外が出ても空。(R3-1)"""
    try:
        live = set(live_ids)
        return select_stores(read_stores(roots(), live), account, live)
    except SHAPE_ERRORS:  # 保存ファイルの形はアプリの更新で変わりうるので、読めなくても一覧は出す
        return NO_DESKTOP
