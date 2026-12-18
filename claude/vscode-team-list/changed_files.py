"""話しているセッションが、タスクを始めたときから変えたファイルを、フォルダの形の JSON にして、標準出力に出す。

使い方: python changed_files.py <フォルダ>
そのフォルダの git の作業ツリーを、始めたとき(既定のブランチとの merge-base)と比べる。
仕様は docs/specs/changed_files.py.md。(ADR 0201-4)
"""
import shutil
import subprocess
import sys
from pathlib import Path

from emit_json import emit

TIMEOUT_SECONDS = 30
ARGV_LENGTH = 2  # スクリプト名と、フォルダ
DEFAULT_BRANCH = "main"
BINARY_SNIFF_BYTES = 8192


class GitError(Exception):
    """git を読めなかった。メッセージは、出力に入れる1行の理由。"""


# ---- 業務の規則(git にもファイルにも触らない) ----

def first_line(text: str) -> str:
    lines = text.strip().splitlines()
    return lines[0] if lines else ""


def checked(run, args: list[str], name: str) -> str:
    """git を動かして標準出力を返す。終了コードが 0 でなければ GitError。"""
    code, out, err = run(args)
    if code != 0:
        raise GitError(f"git {name} が失敗しました(終了コード {code}): {first_line(err)}")
    return out


def find_base(run) -> str:
    """タスクを始めたときのコミット。既定のブランチとの merge-base、無ければ HEAD。"""
    code, out, _ = run(["symbolic-ref", "refs/remotes/origin/HEAD"])
    default = first_line(out) if code == 0 and first_line(out) else DEFAULT_BRANCH
    code, out, _ = run(["merge-base", "HEAD", default])
    if code == 0 and first_line(out):
        return first_line(out)
    return first_line(checked(run, ["rev-parse", "HEAD"], "rev-parse"))


def parse_numstat(out: str) -> list[tuple[str, int, int]]:
    """`git diff --numstat -z` の出力から、(パス, 足した行, 消した行)。バイナリ(`-`)は 0。"""
    changes = []
    for record in out.split("\0"):
        if not record:
            continue
        added, removed, path = record.split("\t", 2)
        changes.append((path, int(added) if added.isdigit() else 0, int(removed) if removed.isdigit() else 0))
    return changes


def folder_tree(changes: list[tuple[str, int, int]]) -> list[dict]:
    """(パス, 足した行, 消した行) の並びを、フォルダの形のノードにする。フォルダが先で、それぞれ名前の順。"""
    root: dict = {"folders": {}, "files": {}}
    for path, added, removed in changes:
        *folders, name = path.split("/")
        level = root
        for folder in folders:
            level = level["folders"].setdefault(folder, {"folders": {}, "files": {}})
        level["files"][name] = (added, removed)

    def nodes(level: dict, prefix: str) -> list[dict]:
        result = [{"label": name, "path": f"{prefix}{name}", "children": nodes(level["folders"][name], f"{prefix}{name}/")}
                  for name in sorted(level["folders"], key=lambda n: (n.casefold(), n))]
        result += [{"label": name, "path": f"{prefix}{name}", "added": level["files"][name][0],
                    "removed": level["files"][name][1]}
                   for name in sorted(level["files"], key=lambda n: (n.casefold(), n))]
        return result
    return nodes(root, "")


def build_changes(run, count_lines) -> dict:
    """git の出力から、{"base", "added", "removed", "nodes"} を作る。読めなければ {"error": ...}。(ADR 0201-4)
    run(args) は、git の引数から (終了コード, 標準出力, 標準エラー) を返す。count_lines(パス) は、新しいファイルの行の数。"""
    try:
        base = find_base(run)
        tracked = parse_numstat(checked(
            run, ["diff", "--numstat", "-z", "--no-renames", "--relative", base], "diff"))
        untracked = [p for p in checked(run, ["ls-files", "-z", "--others", "--exclude-standard"], "ls-files").split("\0") if p]
    except GitError as e:
        return {"error": " ".join(str(e).split())}
    changes = tracked + [(path, count_lines(path), 0) for path in untracked]
    return {"base": base, "added": sum(c[1] for c in changes), "removed": sum(c[2] for c in changes),
            "nodes": folder_tree(changes)}


# ---- git とファイルへの入出力 ----

def run_git(folder: str, args: list[str]) -> tuple[int, str, str]:
    """git を folder で動かして、(終了コード, 標準出力, 標準エラー) を返す。動かせなければ GitError。"""
    exe = shutil.which("git")
    if exe is None:
        raise GitError("git が見つかりません")
    try:
        done = subprocess.run([exe, "-c", "core.quotepath=false", *args], cwd=folder, capture_output=True,
                              check=False, timeout=TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired as e:
        raise GitError(f"git が {TIMEOUT_SECONDS} 秒で終わりませんでした") from e
    except OSError as e:
        raise GitError(f"git を動かせません: {e}") from e
    return done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace")


def count_file_lines(folder, rel: str) -> int:
    """folder の下の rel のファイルの行の数。読めない・バイナリ(NUL を含む)なら 0。"""
    try:
        data = (Path(folder) / rel).read_bytes()
    except OSError:
        return 0
    if b"\0" in data[:BINARY_SNIFF_BYTES]:
        return 0
    return data.count(b"\n") + (1 if data and not data.endswith(b"\n") else 0)


def main(argv: list[str], run_in=run_git, count_in=count_file_lines) -> int:
    if len(argv) != ARGV_LENGTH:
        print("使い方: python changed_files.py <フォルダ>", file=sys.stderr)
        return 2
    folder = argv[1]
    return emit(lambda: build_changes(lambda args: run_in(folder, args), lambda rel: count_in(folder, rel)), (GitError,))


if __name__ == "__main__":
    sys.exit(main(sys.argv))
