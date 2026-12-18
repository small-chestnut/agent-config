"""デスクトップアプリの保存ファイルから、プロセスの止まった会話を読む。team_list.py が使う。

動いているデスクトップアプリのユーザーデータのフォルダの下の `claude-code-sessions/*/*/local_*.json` を読む。
保存ファイルは公開された形式でなく、アプリの更新で変わりうるので、読めなければ何も足さない。
仕様は docs/specs/team_list.py.md。(ADR 0203-1・0204-1)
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
    """保存ファイル1つ分の会話。cli は、話しかけた会話の記録の sessionId(消した後にまだ話しかけていなければ None)。"""
    id: str
    title: str
    cwd: str
    cli: str | None
    last: int


class Store(NamedTuple):
    """保存ファイルのフォルダ `claude-code-sessions/<account>/<org>/` 1つ分。"""
    account: str
    org: str
    records: list[Record]


class Desktop(NamedTuple):
    """records は、今のアカウントの会話(アカウントを読めなければ全部のフォルダから選んだ会話)。
    others は、ほかのアカウントのフォルダの会話の cli(話しかけていない会話は含まない)。"""
    records: list[Record]
    others: set[str]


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
                  last if isinstance(last, int) and not isinstance(last, bool) else 0)


def archived_ids(folder: str) -> set[str]:
    """フォルダの archived-sessions.idx にある local の id。無い・読めなければ空。"""
    try:
        with open(os.path.join(folder, "archived-sessions.idx"), encoding="utf-8") as f:
            ids = json.load(f)["archived"]
        return {i for i in ids if isinstance(i, str)}
    except (OSError, ValueError, KeyError, TypeError):
        return set()


def read_folder(folder: str) -> list[Record]:
    """フォルダの、アーカイブしていない会話の Record。読めないファイルは飛ばす。"""
    archived = archived_ids(folder)
    records = []
    for path in sorted(glob.glob(os.path.join(glob.escape(folder), "local_*.json"))):
        id_ = os.path.basename(path)[:-len(".json")]
        if id_ in archived:
            continue
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("isArchived") is not True and (record := record_of(id_, data)):
            records.append(record)
    return records


def read_stores(roots: list[str]) -> list[Store]:
    """`<root>/claude-code-sessions/<account>/<org>/` のフォルダごとに、Store を返す。"""
    stores = []
    for root in roots:
        pattern = os.path.join(glob.escape(root), "claude-code-sessions", "*", "*")
        for folder in sorted(glob.glob(pattern)):
            if os.path.isdir(folder):
                stores.append(Store(Path(folder).parent.name, Path(folder).name, read_folder(folder)))
    return stores


def choose(stores: list[list[Record]], live_ids) -> list[Record]:
    """動いている会話を持つフォルダの Record の全部。そのフォルダが無ければ、last の最も大きい Record のあるフォルダ。(R1-3)"""
    live = [store for store in stores if any(r.cli in live_ids for r in store if r.cli)]
    if live:
        return [r for store in live for r in store]
    nonempty = [s for s in stores if s]
    return max(nonempty, key=lambda s: max(r.last for r in s)) if nonempty else []


def select_stores(stores: list[Store], account: Account | None, live_ids) -> Desktop:
    """今のアカウントのフォルダだけに choose をかけたものを records に、ほかのフォルダの会話の cli を others にする。
    account が None なら、全部のフォルダに choose をかけ、others は空。(ADR 0204-1)"""
    if account is None:
        return Desktop(choose([s.records for s in stores], live_ids), set())
    mine: list[list[Record]] = []
    others: set[str] = set()
    for store in stores:
        if (store.account, store.org) == (account.uuid, account.org):
            mine.append(store.records)
        else:
            others.update(r.cli for r in store.records if r.cli)
    return Desktop(choose(mine, live_ids), others)


def read_desktop(live_ids, account: Account | None, roots: Callable[[], list[str]] = desktop_roots) -> Desktop:
    """プロセスの止まった会話を含む、今のアカウントのデスクトップアプリの会話。どこで例外が出ても空。(R3-1)"""
    try:
        return select_stores(read_stores(roots()), account, set(live_ids))
    except SHAPE_ERRORS:  # 保存ファイルの形はアプリの更新で変わりうるので、読めなくても一覧は出す
        return NO_DESKTOP
