## 目的: Windows で、文字コード・改行・日本語の扱いの違いで手戻りしない(ADR 0187-2)

- PowerShell 5.1 は、BOM の無い UTF-8 の .ps1 を cp932 で読み、`Set-Content -Encoding utf8` は BOM を付ける。(ADR 0187-2)
- `core.autocrlf=true` の作業コピーは CRLF で、Write は LF で書く。(ADR 0187-2)
- git は日本語のパスを `\347…` の形で出すので、`-c core.quotepath=false` を付ける。(ADR 0187-2)
- `git grep -E` と `wc -m` は日本語をバイトで数えるので、日本語は Python で数える。(ADR 0187-2)
- `python -I` は `PYTHONUTF8` を無視するので、`-X utf8` を付ける。(ADR 0187-2)
