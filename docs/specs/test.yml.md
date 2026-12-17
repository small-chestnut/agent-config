# test.yml

## 振る舞い

- `.github/workflows/test.yml` は、どのブランチへの push でも、lint のコマンド(`python scripts/lint.py`)と、small と medium のテストのコマンド(`python -m unittest discover -s tests -p "*test_*.py"`)を GitHub Actions で実行する。タグの push では実行しない。(ADR 0124-1・0141-1・0147-1)
- ランナーは Linux。(ADR 0124-1)
- 同じブランチに続けて push すると、main 以外では、前の実行を取り消して新しい実行だけを残す。main では、どの push の実行も取り消さない。
- ワークフローは、リポジトリの中身を読む権限だけを持つ。ただし、プラグインを置くジョブだけは、書く権限を持つ。
- main への push では、lint とテストが成功した後に、`python scripts/build_plugin.py <出力先>` で作ったプラグイン(`<出力先>/plugin/` の中身)を、ブランチ `plugin` の根に置き換えてコミットし、push する。中身が前と同じならコミットしない。コミットメッセージには、元にした main のコミットの id を書く。ブランチ `plugin` が無ければ、履歴の無いブランチとして作る。履歴を消す push はしない。(ADR 0190-6)
- テストと lint を実行するだけで、マージも push も止めない。main の保護ブランチは、この実行の成功を求めない。(ADR 0124-2)
