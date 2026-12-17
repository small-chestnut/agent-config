"""claude/ の下から、配るプラグインを作る。

使い方: python scripts/build_plugin.py <出力先>
claude/ の下の全部のファイルを <出力先>/plugin/ に写す。拡張子が .md のファイルは、ADR の番号の括弧を消して写す。
仕様は docs/specs/build_plugin.py.md。
"""
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ADR_NUMBERS = re.compile(r"\(ADR \d{4}-\d+(・\d{4}-\d+)*\)")


# ---- 業務の規則(ファイルに触らない) ----

def strip_adr(text: str) -> str:
    """md の文書から、agent-config の ADR の番号の括弧を消す。"""
    return ADR_NUMBERS.sub("", text)


# ---- ファイルの読み書き ----

def plugin_files(source: Path) -> list[Path]:
    """source の下の全部のファイル。__pycache__ の下は除く。"""
    return sorted(p for p in source.rglob("*")
                  if p.is_file() and "__pycache__" not in p.relative_to(source).parts)


def copy_file(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    data = src.read_bytes()
    if src.suffix == ".md":
        data = strip_adr(data.decode("utf-8")).encode("utf-8")
    dst.write_bytes(data)


def build(out: Path, root: Path = ROOT) -> int:
    source = root / "claude"
    if not (source / ".claude-plugin" / "plugin.json").is_file():
        print(f"{source / '.claude-plugin' / 'plugin.json'} が無いので、何も写さずに止めました。", file=sys.stderr)
        return 1
    target = out / "plugin"
    if target.exists():
        shutil.rmtree(target)
    files = plugin_files(source)
    for src in files:
        copy_file(src, target / src.relative_to(source))
    print(f"{len(files)} 個のファイルを {target} に写しました。")
    return 0


def main(argv: list[str]) -> int:
    args = argv[1:]
    if len(args) != 1:
        print("使い方: python scripts/build_plugin.py <出力先>", file=sys.stderr)
        return 2
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    return build(Path(args[0]).resolve())


if __name__ == "__main__":
    sys.exit(main(sys.argv))
