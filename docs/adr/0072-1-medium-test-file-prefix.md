# 0072-1 agent-config の medium のテストは、ファイル名のプレフィックスに `medium_` を付ける

状態: 採用
日付: 2026-11-12
対象: 全体

## 決めたこと

unittest にはテストサイズのタグが無いので、medium のテストのファイル名を `medium_test_<対象>.py` にし、small だけは discover の既定のパターンで、small と medium は `-p "*test_*.py"` で実行する。

## 捨てた案

1. 全体の既定のとおり、ファイル名に `.medium` を入れる(`test_<対象>.medium.py`)。discover は点を含む名前をモジュールとして読めず、エラーを出さずに読み飛ばすので、medium のテストが一度も実行されない(ローカルの Python 3.14 で、`-p "*.medium.py"` でも0件だった)。
2. 名前のサフィックスに `_medium` を付ける(`test_<対象>_medium.py`)。discover の既定のパターン `test*.py` に当たり、`-p` には除く除外するパターンが無いので、small だけを実行するコマンドが作れない。
3. medium のテストを `tests/medium/` に分ける。ADR 0009-2 が、テストサイズでフォルダを分ける案を捨てている。
4. pytest に替え、マーカーで印を付ける。標準ライブラリだけで流せる今のテストに、テストを実行するためだけの依存を足し、どの PC にも入れることになる。
5. medium のテストのクラスに、環境変数が無ければ飛ばす印(`unittest.skipUnless`)を付ける。環境変数を前に置く書き方が PowerShell と bash で違い、どちらも検証コマンドのプレフィックス(ADR 0011-2)で始まらなくなる。

## 理由

1. ファイル名のプレフィックスの `medium_` は grep で見つかり、discover の `-p` だけで、small だけと small と medium を選んで実行できる(ADR 0009-2 の理由1・2)。
2. `medium_test_<対象>.py` は Python のモジュール名として読めるので、変えた所だけを実行する `python -m unittest tests/<テストのファイル>.py` がそのまま使える。
3. テストサイズをファイル名のパターンで分けて別々に実行するのは、Maven の Failsafe プラグインが結合テストを `*IT.java` などの名前のパターンで選ぶ(https://maven.apache.org/surefire/maven-failsafe-plugin/integration-test-mojo.html の includes の既定)のと同じベストプラクティス。
