# changed_files.py

## 振る舞い

- `python changed_files.py <フォルダ>` で、そのフォルダの git の作業ツリーが、タスクを始めたときから変えたファイルを、フォルダの形の JSON にして標準出力に1行で出す(UTF-8)。引数が1つでないときは、使い方を標準エラーに出し、終了コード 2 で終わる。(ADR 0201-4)
- タスクを始めたときは、`git merge-base HEAD <既定のブランチ>`。既定のブランチは `git symbolic-ref refs/remotes/origin/HEAD` の指すブランチ、無ければ `main`。merge-base が無ければ `HEAD`。
- 変えたファイルは、`git diff --numstat --no-renames --relative <始めたとき>`(作業ツリーとの比較)の足した行と消した行の数と、`git ls-files --others --exclude-standard` の新しいファイル(足した行はそのファイルの行の数、消した行は 0)。バイナリのファイルは、どちらも 0。
- 出力は `{"base": "<コミット>", "added": <合計>, "removed": <合計>, "nodes": [<ノード>]}`。フォルダのノードは `{"label", "path", "children"}`、ファイルのノードは `{"label", "path", "added", "removed"}`。`path` は引数のフォルダからの相対パスで、区切りは `/`。同じ階層では、フォルダが先で、それぞれ名前の順。
- 引数が git のフォルダでないか、git が無い・失敗した・30 秒で終わらないときは、`{"error": "<1行の理由>"}` を出し、終了コード 0 で終わる。
