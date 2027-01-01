"""利用者が管理者相当のリポジトリで、セッションの始めに、そのリポジトリでだけの規則を Claude に読ませるフック。

SessionStart で、リポジトリの全部のリモートで利用者が GitHub の管理者なら(リモートが無いリポジトリも)、
admin_repo_rules.md の中身の ${CLAUDE_PLUGIN_ROOT} をプラグインの根のパスに置き換えた文を、追加の文脈で渡す。
圧縮の後は、インストールされている最新の版から読む。(ADR 0216-3)
判定できなければ何も渡さない。
仕様は docs/specs/load_admin_repo_rules.py.md。(ADR 0189-2)
"""
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

from hook_event import read_event, write_additional_context
from latest_plugin import latest_plugin_root

PLUGIN_ROOT = Path(__file__).resolve().parents[1]
TIMEOUT_SECONDS = 10

# https・ssh・scp 形式の GitHub の URL から、持ち主と名前を取る
GITHUB_URL = re.compile(
    r"^(?:https?://(?:[^/@]+@)?|ssh://(?:[^/@]+@)?|[^/@:]+@)github\.com[:/]"
    r"(?P<owner>[A-Za-z0-9_.-]+)/(?P<name>[A-Za-z0-9_.-]+?)(?:\.git)?/?$")


def run_command(args: list[str], timeout: float) -> subprocess.CompletedProcess:
    """args のコマンドを timeout 秒まで待って動かし、標準出力と標準エラーを文字列で取る。(テストが差し替える)"""
    return subprocess.run(args, capture_output=True, text=True, encoding="utf-8",
                          timeout=timeout, check=False)


def github_repo(url: str) -> str | None:
    """GitHub の URL の `持ち主/名前`。GitHub の URL でなければ None。"""
    match = GITHUB_URL.match(url.strip())
    return f"{match['owner']}/{match['name']}" if match else None


def is_admin_repo(cwd: str) -> bool:
    """cwd のリポジトリで、利用者が管理者相当か。

    git のリポジトリで、リモートが1つも無いか、リモートの1つ1つが GitHub の URL で `gh api` の permissions.admin が true。
    git のリポジトリでない・GitHub でないリモートがある・gh が無いか失敗する・全体で10秒を超えるときは False。
    """
    deadline = time.monotonic() + TIMEOUT_SECONDS

    def call(args: list[str]) -> subprocess.CompletedProcess:
        left = deadline - time.monotonic()
        if left <= 0:
            raise subprocess.TimeoutExpired(args, TIMEOUT_SECONDS)
        return run_command(args, left)

    try:
        if call(["git", "-C", cwd, "rev-parse", "--is-inside-work-tree"]).returncode != 0:
            return False
        listed = call(["git", "-C", cwd, "remote"])
        if listed.returncode != 0:
            return False
        for name in listed.stdout.split():
            got = call(["git", "-C", cwd, "remote", "get-url", name])
            repo = github_repo(got.stdout) if got.returncode == 0 else None
            if repo is None:
                return False
            answer = call(["gh", "api", f"repos/{repo}"])
            if answer.returncode != 0 or not is_admin(answer.stdout):
                return False
    except (OSError, subprocess.SubprocessError):
        return False
    return True


def is_admin(api_output: str) -> bool:
    """`gh api repos/<持ち主>/<名前>` の出力で、permissions.admin が true か。"""
    try:
        permissions = json.loads(api_output).get("permissions")
    except (ValueError, AttributeError):
        return False
    return isinstance(permissions, dict) and permissions.get("admin") is True


def main() -> int:
    event = read_event() or {}
    cwd = event.get("cwd")
    if not isinstance(cwd, str) or not cwd:
        cwd = os.getcwd()
    if is_admin_repo(cwd):
        plugin_root = latest_plugin_root(PLUGIN_ROOT) if event.get("source") == "compact" else PLUGIN_ROOT
        try:
            rules = (plugin_root / "hooks" / "admin_repo_rules.md").read_text(encoding="utf-8").strip()
        except (OSError, ValueError):
            return 0
        write_additional_context("SessionStart", rules.replace("${CLAUDE_PLUGIN_ROOT}", plugin_root.as_posix()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
