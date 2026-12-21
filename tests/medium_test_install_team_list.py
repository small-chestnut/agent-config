"""claude/vscode-team-list/install_team_list.py が作る .vsix の中身のテスト。

仕様は docs/specs/install_team_list.py.md。(ADR 0200-1)
拡張機能のファイルを読み、一時フォルダに .vsix(zip)を書くので medium。
実行(この階層で): python -m unittest tests/medium_test_install_team_list.py
"""
import json
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "claude" / "vscode-team-list"))
import install_team_list as target


class vsixの中身(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.work = Path(folder.name)

    def build(self, files, name="a.vsix"):
        version = target.content_version(files)
        path = target.write_vsix(target.vsix_entries(files, version), self.work / name)
        return version, zipfile.ZipFile(path)

    def test_マニフェストと_extensionの下の4種のファイルが入る(self):
        files = target.collect_files()
        version, archive = self.build(files)
        self.assertEqual(sorted(archive.namelist()), sorted([
            "[Content_Types].xml", "extension.vsixmanifest", "extension/package.json",
            "extension/extension.js", "extension/team_list.py", "extension/changed_files.py", "extension/emit_json.py",
            "extension/desktop_sessions.py", "extension/account.py", "extension/release_desktop_process.py",
            "extension/resources/team.svg",
            "extension/resources/blank.svg"]))
        manifest = archive.read("extension.vsixmanifest").decode("utf-8")
        self.assertIn(f'Id="team-list" Version="{version}" Publisher="agent-config"', manifest)

    def test_package_jsonのversionを中身から決めた版に書き換える(self):
        version, archive = self.build(target.collect_files())
        package = json.loads(archive.read("extension/package.json"))
        self.assertEqual((package["version"], package["publisher"], package["name"]),
                         (version, "agent-config", "team-list"))

    def test_ファイルの中身は元のまま入る(self):
        files = target.collect_files()
        _, archive = self.build(files)
        for name in ("extension.js", "team_list.py", "changed_files.py", "resources/team.svg"):
            self.assertEqual(archive.read(f"extension/{name}"), files[name])

    def test_中身を変えると版が変わる(self):
        files = target.collect_files()
        changed = {**files, "extension.js": files["extension.js"] + b"\n// changed\n"}
        first, _ = self.build(files, "a.vsix")
        second, _ = self.build(changed, "b.vsix")
        self.assertNotEqual(first, second)

    def test_collect_filesは_install_team_list_pyを含まない(self):
        self.assertNotIn("install_team_list.py", target.collect_files())

    def test_入れていなければ_vsixを作って_install_extensionを呼ぶ(self):
        calls = []

        def code(args):
            calls.append(args)
            return 0, "", ""

        message = target.install(target.collect_files(), code, self.work)
        self.assertEqual(message, "チームの一覧の拡張機能を入れました")
        self.assertEqual([c[0] for c in calls], ["--list-extensions", "--install-extension"])
        self.assertEqual(calls[1][2], "--force")
        self.assertTrue(Path(calls[1][1]).is_file())


if __name__ == "__main__":
    unittest.main()
