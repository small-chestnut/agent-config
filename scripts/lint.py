"""lint のコマンド。今のフォルダをリポジトリのルートとして、ruff と jscpd を両方実行する。

仕様は docs/specs/lint.py.md。
実行(リポジトリのルートで): python scripts/lint.py
"""
import shutil
import subprocess
import sys

JSCPD_VERSION = "5.4.3"
JSCPD_OPTIONS = [
    "--format", "python",
    "--ignore", "**/.claude/worktrees/**",
    "--exit-code", "1",  # 値を省けるオプションなので、続く調べるフォルダを値と読まれないよう 1 を書く
]


def jscpd():
    """npx で、決めた版の jscpd を実行するコマンドの頭。"""
    return [shutil.which("npx") or "npx", "--yes", f"jscpd@{JSCPD_VERSION}"]


def jscpd_command():
    """リポジトリを調べる jscpd のコマンド。"""
    return [*jscpd(), *JSCPD_OPTIONS, "."]


def main():
    commands = [[sys.executable, "-m", "ruff", "check", "."], jscpd_command()]
    # 片方が失敗しても、もう片方も実行して、違反を一度に全部見せる
    codes = [subprocess.run(command, check=False).returncode for command in commands]
    return 0 if all(code == 0 for code in codes) else 1


if __name__ == "__main__":
    sys.exit(main())
