"""信頼の記録の無い git の worktree を cwd にした start_session を、走らせる前に止める(Claude Code の PreToolUse フック)。

そこで開くと、フォルダを信頼するかを利用者が聞かれるので、worktree はアプリに作らせる(ADR 0215-1)。
止めたら stderr にアプリに作らせるよう書いて exit 2(セッションは開始されない)。
"""
import json
import os
import sys
from pathlib import Path

from hook_event import read_event

MESSAGE = ("git で作った worktree でセッションを開くのを止めました。"
           "ここで開くと、このフォルダを信頼するかを、利用者が聞かれます。"
           "新しいタスクの worktree は、cwd を渡さないか、リポジトリ本体のフォルダを cwd にして、"
           "start_session の use_worktree: true でアプリに作らせ、"
           "アプリがほかのタスクのフォルダを使い回しても、そのまま使ってください。"
           "アプリが作った worktree なのに止まったら、止まったことと、このフォルダのパスを、利用者に伝えてください。")


def worktree_root(folder: Path) -> Path | None:
    """folder を含む git の worktree のいちばん上のフォルダ。git の worktree の中でなければ None。"""
    for root in (folder, *folder.parents):
        git = root / ".git"
        if not git.exists():
            continue
        if not git.is_file():
            return None
        try:
            text = git.read_text(encoding="utf-8")
        except (OSError, ValueError):
            return None
        # worktree の .git は <リポジトリの .git>/worktrees/<名前> を、サブモジュールの .git は …/modules/<名前> を指す
        gitdir = Path(text.removeprefix("gitdir:").strip())
        return root if gitdir.parent.name == "worktrees" else None
    return None


def read_projects() -> dict | None:
    """.claude.json の projects。読めないか、形が違えば None。"""
    folder = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~")
    try:
        config = json.loads((Path(folder) / ".claude.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    projects = config.get("projects") if isinstance(config, dict) else None
    return projects if isinstance(projects, dict) else None


def path_key(path: str | Path) -> str:
    """区切りと、Windows では大文字と小文字の違いをそろえた、比べるためのパス。"""
    return os.path.normcase(os.path.normpath(path)).replace("\\", "/")


def is_trusted(folder: Path, root: Path, projects: dict) -> bool:
    """folder から root までのどれかのフォルダに、信頼の記録があるか。"""
    trusted = {path_key(path) for path, project in projects.items()
               if isinstance(project, dict) and project.get("hasTrustDialogAccepted") is True}
    return any(path_key(f) in trusted
               for f in (folder, *folder.parents) if f.is_relative_to(root))


def should_block(tool_input: dict) -> bool:
    cwd = tool_input.get("cwd")
    if not cwd or tool_input.get("host") or tool_input.get("target") not in (None, "local"):
        return False
    folder = Path(os.path.abspath(os.path.expanduser(cwd)))
    root = worktree_root(folder)
    if root is None:
        return False
    projects = read_projects()
    return projects is not None and not is_trusted(folder, root, projects)


def main() -> int:
    event = read_event()
    if event is None or not should_block(event.get("tool_input") or {}):
        return 0
    sys.stderr.reconfigure(encoding="utf-8")
    print(MESSAGE, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
