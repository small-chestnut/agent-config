"""VS Code の Claude が今ログインしているアカウントと、会話の記録の持ち主を読む。team_list.py が使う。

アカウントは `.claude.json` の `oauthAccount`、持ち主は会話の記録 `projects/*/<sessionId>.jsonl` の
`session-owner` の行。どちらも公開された形式でなく、アプリの更新で変わりうるので、読めなければ None を返す。
仕様は docs/specs/team_list.py.md。(ADR 0204-1)
"""
import glob
import json
import os
import re
from pathlib import Path
from typing import NamedTuple

SESSION_ID = re.compile(r"^[A-Za-z0-9_-]+$")
OWNER_TYPE = "session-owner"
UNREADABLE = "アカウントを読めません"


class Account(NamedTuple):
    """アカウントは (uuid, org) の組。org_name と plan は、無ければ空。"""
    uuid: str
    org: str
    email: str
    org_name: str
    plan: str


def optional_text(value) -> str:
    return value if isinstance(value, str) else ""


def read_account(config_dir: str | None = None) -> Account | None:
    """config_dir(省くと、環境変数 CLAUDE_CONFIG_DIR があればその値、無ければ `~`)の下の `.claude.json` から、今のアカウントを読む。
    ファイルが無い・JSON でない・必須の値(uuid・org・email)が空か文字列でなければ None。"""
    folder = config_dir if config_dir is not None else os.environ.get("CLAUDE_CONFIG_DIR") or str(Path.home())
    try:
        with open(os.path.join(folder, ".claude.json"), encoding="utf-8") as f:
            oauth = json.load(f)["oauthAccount"]
        uuid, org, email = (oauth[key] for key in ("accountUuid", "organizationUuid", "emailAddress"))
        if not all(isinstance(v, str) and v for v in (uuid, org, email)):
            return None
        return Account(uuid, org, email, optional_text(oauth.get("organizationName")), optional_text(oauth.get("planDisplayName")))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None


def owner_of(line: str) -> tuple[str, str] | None:
    """会話の記録の1行が session-owner なら (accountUuid, organizationUuid)。ほかは None。"""
    try:
        data = json.loads(line)
        if data["type"] != OWNER_TYPE:
            return None
        account, org = data["accountUuid"], data["organizationUuid"]
    except (ValueError, KeyError, TypeError):
        return None
    return (account, org) if isinstance(account, str) and isinstance(org, str) else None


def read_owner(session_id: str, projects: Path) -> tuple[str, str] | None:
    """`<projects>/*/<session_id>.jsonl` の、type が session-owner の最後の行の (accountUuid, organizationUuid)。
    ファイルが無い・その行が無い・読めなければ None。記録は数 MB になるので、session-owner を含まない行は JSON として読まない。"""
    if not SESSION_ID.match(session_id):
        return None
    owner = None
    for path in glob.glob(os.path.join(glob.escape(str(projects)), "*", f"{session_id}.jsonl")):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if OWNER_TYPE in line and (found := owner_of(line)):
                        owner = found
        except OSError:
            return None
    return owner


def label(account: Account | None) -> str:
    """一覧の見出しの横に出す名前。`<email> · <組織>（<プラン>）`。個人の組織の既定の名前と空の組織・プランは省く。"""
    if account is None:
        return UNREADABLE
    text = account.email
    if account.org_name and account.org_name != f"{account.email}'s Organization":
        text += f" · {account.org_name}"
    return f"{text}（{account.plan}）" if account.plan else text
