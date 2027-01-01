"""圧縮の直後に渡す規則を読む、インストールされている最新の版のプラグインの根を選ぶ。フックが import して使う。

仕様は docs/specs/plugin.md の「最新の版」の行。
"""
import json
import os
from pathlib import Path


def config_dir() -> Path:
    return Path(os.environ.get("CLAUDE_CONFIG_DIR") or Path.home() / ".claude")


def latest_plugin_root(plugin_root: Path) -> Path:
    """plugin_root と同じ親フォルダに今もある版のうち、最も新しく更新されたものの根。選べなければ plugin_root。(ADR 0216-3)

    動いているセッションのフックは、開始か再開のときの版のまま動くので、後からインストールされた版をここで探す。
    """
    try:
        installed = json.loads((config_dir() / "plugins" / "installed_plugins.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return plugin_root
    plugins = installed.get("plugins") if isinstance(installed, dict) else None
    if not isinstance(plugins, dict):
        return plugin_root
    latest, latest_updated = plugin_root, ""
    for items in plugins.values():
        for item in items if isinstance(items, list) else []:
            if not isinstance(item, dict):
                continue
            path, updated = item.get("installPath"), item.get("lastUpdated")
            if not isinstance(path, str) or not isinstance(updated, str) or updated <= latest_updated:
                continue
            root = Path(path)
            if root.parent.resolve() == plugin_root.parent.resolve() and root.is_dir():
                latest, latest_updated = root.resolve(), updated
    return latest
