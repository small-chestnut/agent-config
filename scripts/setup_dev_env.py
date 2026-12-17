"""環境構築のスクリプト。lint のコマンドが使う道具を入れる。Node.js が要る。

実行(リポジトリのルートで): python scripts/setup_dev_env.py
"""
import subprocess
import sys

from lint import jscpd


def main():
    steps = [
        [sys.executable, "-m", "pip", "install", "-r", "requirements-dev.txt"],
        # Node.js があることを確かめ、決めた版の jscpd を取ってくる
        [*jscpd(), "--version"],
    ]
    for step in steps:
        if subprocess.run(step, check=False).returncode != 0:
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
