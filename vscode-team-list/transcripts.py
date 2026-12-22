"""会話の記録 `projects/*/<sessionId>.jsonl` のファイルを、会話の id から引く。team_list.py が使う。

projects の下は数千フォルダになり、会話ごとに探すと一覧の更新が打ち切られるので、フォルダは1回だけ調べる。
仕様は docs/specs/team_list.py.md。
"""
import glob
import os
from pathlib import Path


def projects_dir() -> Path:
    """会話の記録のフォルダ。環境変数 CLAUDE_CONFIG_DIR があればその下の、無ければ `~/.claude` の下の projects。"""
    config = os.environ.get("CLAUDE_CONFIG_DIR")
    return (Path(config) if config else Path.home() / ".claude") / "projects"


def find_transcripts(projects: Path | None = None) -> dict[str, list[str]]:
    """`<projects>/*/<sessionId>.jsonl` の、sessionId からパスの一覧を引く辞書。フォルダが無ければ空。
    projects は、省くと projects_dir()。"""
    root = projects if projects is not None else projects_dir()
    found: dict[str, list[str]] = {}
    for path in glob.glob(os.path.join(glob.escape(str(root)), "*", "*.jsonl")):
        found.setdefault(Path(path).stem, []).append(path)
    return found
