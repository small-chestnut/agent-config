"""チームの一覧の拡張機能を、VS Code に入れる。

使い方: python install_team_list.py
拡張機能のファイルの中身から版を決め、その版が入っていなければ、.vsix を作って `code --install-extension` で入れる。
仕様は docs/specs/install_team_list.py.md。(ADR 0200-1)
"""
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PUBLISHER, NAME = "agent-config", "team-list"
EXTENSION_ID = f"{PUBLISHER}.{NAME}"
SOURCES = ("package.json", "extension.js", "team_list.py", "changed_files.py", "emit_json.py", "desktop_sessions.py", "account.py", "release_desktop_process.py", "resources")

CONTENT_TYPES = """<?xml version="1.0" encoding="utf-8"?>
<Types>
  <Default Extension=".json" ContentType="application/json"/>
  <Default Extension=".js" ContentType="application/javascript"/>
  <Default Extension=".py" ContentType="text/plain"/>
  <Default Extension=".svg" ContentType="image/svg+xml"/>
  <Default Extension=".vsixmanifest" ContentType="text/xml"/>
</Types>
"""

MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011">
  <Metadata>
    <Identity Language="en-US" Id="{name}" Version="{version}" Publisher="{publisher}"/>
    <DisplayName>{display}</DisplayName>
    <Description xml:space="preserve">{description}</Description>
    <Categories>Other</Categories>
    <GalleryFlags>Public</GalleryFlags>
    <Properties>
      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="{engine}"/>
    </Properties>
  </Metadata>
  <Installation>
    <InstallationTarget Id="Microsoft.VisualStudio.Code"/>
  </Installation>
  <Dependencies/>
  <Assets>
    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>
  </Assets>
</PackageManifest>
"""


class CodeMissing(Exception):
    """`code` コマンドが見つからない。"""


# ---- 業務の規則(ファイルにも code にも触らない) ----

def content_version(files: dict[str, bytes]) -> str:
    """ファイルの中身(パスと中身)の SHA-256 の先頭8桁を16進数として読んだ整数 n で、版 1.0.<n>。"""
    digest = hashlib.sha256()
    for rel in sorted(files):
        digest.update(rel.encode("utf-8") + b"\0" + files[rel] + b"\0")
    return f"1.0.{int(digest.hexdigest()[:8], 16)}"


def is_installed(listing: str, version: str) -> bool:
    """`code --list-extensions --show-versions` の出力に、この版が入っているか。"""
    wanted = f"{EXTENSION_ID}@{version}".lower()
    return wanted in (line.strip().lower() for line in listing.splitlines())


def vsix_entries(files: dict[str, bytes], version: str) -> dict[str, bytes]:
    """.vsix に入れるファイル({zip の中のパス: 中身})。extension/package.json の version は、決めた版に書き換える。"""
    package = json.loads(files["package.json"].decode("utf-8"))
    package["version"] = version
    manifest = MANIFEST.format(
        name=NAME, version=version, publisher=PUBLISHER, display=package["displayName"],
        description=package["description"], engine=package["engines"]["vscode"])
    entries = {f"extension/{rel}": data for rel, data in files.items()}
    entries["extension/package.json"] = json.dumps(package, ensure_ascii=False, indent=2).encode("utf-8")
    entries["extension.vsixmanifest"] = manifest.encode("utf-8")
    entries["[Content_Types].xml"] = CONTENT_TYPES.encode("utf-8")
    return entries


def install(files: dict[str, bytes], run, workdir: Path) -> str:
    """その版が入っていなければ、workdir に .vsix を作って入れる。標準出力に出す1行を返す。
    run(引数) は code を動かして、(終了コード, 標準出力, 標準エラー) を返す。"""
    version = content_version(files)
    code, listing, err = run(["--list-extensions", "--show-versions"])
    if code != 0:
        raise RuntimeError(f"code --list-extensions が失敗しました: {err.strip()}")
    if is_installed(listing, version):
        return "チームの一覧の拡張機能は入っています"
    vsix = write_vsix(vsix_entries(files, version), workdir / f"{EXTENSION_ID}-{version}.vsix")
    code, out, err = run(["--install-extension", str(vsix), "--force"])
    if code != 0:
        raise RuntimeError(f"code --install-extension が失敗しました: {(err or out).strip()}")
    return "チームの一覧の拡張機能を入れました"


# ---- ファイルと code への入出力 ----

def collect_files(root: Path = HERE) -> dict[str, bytes]:
    """拡張機能のファイル({root からのパス: 中身})。"""
    found = {}
    for name in SOURCES:
        path = root / name
        for file in sorted(path.rglob("*")) if path.is_dir() else [path]:
            if file.is_file():
                found[file.relative_to(root).as_posix()] = file.read_bytes()
    return found


def write_vsix(entries: dict[str, bytes], dest: Path) -> Path:
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, data in entries.items():
            archive.writestr(name, data)
    return dest


def run_code(args: list[str]) -> tuple[int, str, str]:
    exe = shutil.which("code")
    if exe is None:
        raise CodeMissing
    done = subprocess.run([exe, *args], capture_output=True, check=False)
    return (done.returncode, done.stdout.decode("utf-8", "replace"), done.stderr.decode("utf-8", "replace"))


def main(argv: list[str], run=run_code) -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    if len(argv) != 1:
        print("使い方: python install_team_list.py", file=sys.stderr)
        return 2
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as workdir:
            print(install(collect_files(), run, Path(workdir)))
    except CodeMissing:
        print("VS Code の code コマンドが見つからないので、チームの一覧の拡張機能を入れていません", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(f"{e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
