"""テストの共通の部品(フックの読み込み・フックの実行・git のリポジトリ作り)。

ファイル名が test で始まらず test_ を含まないので、テストとして集められない。
テストからは、テストのファイルのフォルダを sys.path に足してから import する。
"""
import importlib.util
import io
import json
import os
import subprocess
import sys
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
HOOKS = ROOT / "claude" / "hooks"


def load_hook(name: str):
    """claude/hooks/<name>.py をモジュールとして読み込む。フックどうしの import のため claude/hooks を sys.path に足す。"""
    if str(HOOKS) not in sys.path:
        sys.path.insert(0, str(HOOKS))
    spec = importlib.util.spec_from_file_location(name, HOOKS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def run_main(main, stdin: bytes, argv: list[str] | None = None) -> tuple[int, str, str]:
    """フックの main を同じプロセスで、標準入出力(と argv)を差し替えて動かし、(終了コード, 標準出力, 標準エラー) を返す。"""
    saved = sys.stdin, sys.stdout, sys.stderr
    stdout = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    stderr = io.TextIOWrapper(io.BytesIO(), encoding="utf-8")
    sys.stdin = io.TextIOWrapper(io.BytesIO(stdin), encoding="utf-8")
    sys.stdout, sys.stderr = stdout, stderr
    try:
        with mock.patch.object(sys, "argv", argv if argv is not None else sys.argv):
            code = main()
        stdout.flush()
        stderr.flush()
        return (code, stdout.buffer.getvalue().decode("utf-8"),
                stderr.buffer.getvalue().decode("utf-8"))
    finally:
        sys.stdin, sys.stdout, sys.stderr = saved


def init_repo(root: Path) -> None:
    """root に、利用者の名前とメールを設定した git のリポジトリを作る。"""
    for args in (["init", "-q"], ["config", "user.email", "t@example.com"], ["config", "user.name", "t"]):
        subprocess.run(["git", *args], cwd=root, check=True)


def make_repo(root: Path, files: dict[str, str]) -> None:
    """root に init_repo でリポジトリを作り、files({root からのパス: 中身})をコミットする。"""
    init_repo(root)
    for rel, text in files.items():
        (root / rel).write_text(text, encoding="utf-8")
    subprocess.run(["git", "add", "."], cwd=root, check=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True)


def make_remote_and_clone(root: Path, clone: str) -> tuple[dict, Path, Path]:
    """root に、空の git の設定と作者を決めた環境変数で、裸のリモート remote.git(既定のブランチは main)と、
    その clone root/<clone> を作る。(環境変数, リモート, clone) を返す。"""
    empty_config = root / "gitconfig"
    empty_config.write_text("", encoding="utf-8")
    env = dict(os.environ, GIT_CONFIG_GLOBAL=str(empty_config), GIT_CONFIG_NOSYSTEM="1",
               GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@example.com",
               GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@example.com")
    remote, work = root / "remote.git", root / clone
    for args in (["init", "--bare", "-b", "main", str(remote)], ["clone", str(remote), str(work)]):
        subprocess.run(["git", *args], cwd=root, env=env, check=True, capture_output=True)
    return env, remote, work


def run_script(script: Path, *args: str, event=None, **kwargs) -> subprocess.CompletedProcess:
    """スクリプトを別のプロセスで動かし、標準出力と標準エラーを取る。
    event があれば、標準入力に UTF-8 で渡す(文字列でなければ JSON にする)。"""
    if event is not None:
        text = event if isinstance(event, str) else json.dumps(event)
        kwargs["input"] = text.encode("utf-8")
    return subprocess.run([sys.executable, str(script), *args], capture_output=True, check=False, **kwargs)
