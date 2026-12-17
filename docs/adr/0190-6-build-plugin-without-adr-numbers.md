# 0190-6 配るプラグインは、ADR の番号の括弧を消してビルドし、GitHub ではブランチ `plugin` に、利用者の PC ではインストールがローカルのフォルダに置く

状態: 採用
日付: 2026-12-17
対象: 全体
決定者: Claude
置き換える: 0170-4 の、インストールが括弧を消す所

## 前提

1. ADR 0170-4 は、ほかのリポジトリの作業で読まれる文から「(ADR …)」の括弧を消し、リポジトリの `claude/` の下には残すと決めた。
2. マーケットプレイスのプラグインは、ソースのファイルをそのまま使い、読むときに中身を変える仕組みは無い(https://code.claude.com/docs/en/plugins/loading.md)。
3. マーケットプレイスの定義は、プラグインのソースに、GitHub のリポジトリのブランチを指せる(https://code.claude.com/docs/en/plugins/marketplace-reference.md)。
4. ローカルのフォルダのマーケットプレイスは、置いたファイルをその場で読む(https://code.claude.com/docs/en/plugins/loading.md)。

## 決めたこと

`scripts/build_plugin.py` が、`claude/` から、.md のファイルの「(ADR …)」の括弧を消したプラグインを作る。GitHub Actions は、main への push のたびに、それをブランチ `plugin` にコミットする。`install.ps1`・`install.sh` は、同じスクリプトで、利用者の PC のフォルダにプラグインを作り、マーケットプレイスとして登録して入れる。

## 捨てた案

1. 括弧を付けたまま配る: ADR 0170-4 の捨てた案2と同じ。
2. 括弧を消した写しを main にコミットする: 同じ文が2か所にでき、どちらを直すかで迷う。
3. 利用者の PC にも、GitHub のブランチ `plugin` から入れる: マージの直後のインストールが、GitHub Actions のビルドを待つことになる。

## 理由

1. ADR 0170-4 の理由を、プラグインでも保つ。
2. ビルドのスクリプトを1つにして、GitHub と利用者の PC で、配る中身が食い違わない。
