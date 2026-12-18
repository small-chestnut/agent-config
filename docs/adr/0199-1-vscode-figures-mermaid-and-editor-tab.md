# 0199-1 VS Code の中では、図を mermaid のコードブロックで会話に出し、モックアップ・画像・SVG はファイルに描いて `code -r` でエディタのタブに開く

状態: 提案
日付: 2026-12-18
対象: 全体
決定者: Claude

## 前提

1. VS Code の中の Claude Code のセッション(`claude --bg` で始めたものも)には、デスクトップアプリの `show_widget`(会話の中に HTML か SVG を出す道具)と `SendUserFile` が無い。
2. VS Code の拡張機能 Claude Code 2.1.352 の会話の画面は、mermaid のコードブロックを図に描き(設定 `diagrams` が既定で有効。描けないときはコードのまま出す)、Markdown の表を表に出す。生の HTML は出さず(`skipHtml`)、画像は `data:` の URI のほかは「Image blocked」になり、ファイルのパスの画像は、押すとそのファイルを開くリンクになる(2026-12-18 に、この PC の拡張機能の `webview/index.js` を読んだ)。
3. VS Code 1.151 は、`*.{jpg,jpe,jpeg,png,bmp,gif,ico,webp,avif,svg}` を、組み込みの画像プレビュー(`imagePreview.previewEditor`、priority `builtin`)で開く。`code -r <パス>` で開くと、SVG も PNG もコードでなく絵として開く(2026-12-18 に、この PC の VS Code の `workbench.desktop.main.js` を読んだ)。

## 決めたこと

`show_widget` が道具に無いときは、図は mermaid のコードブロックで会話に出し、mermaid で描けない図とモックアップ・画像は SVG か PNG のファイルに描いて、補足の文を書く前に `code -r <パス>` で VS Code のエディタのタブに開く。

## 捨てた案

1. HTML か SVG を会話の文に直接書く: 会話の画面は生の HTML を出さない(前提2)。
2. SVG を `data:` の URI の画像にして会話の中に出す: 応答の文に、SVG を URI エンコードか base64 にした長い文字列を一字も崩さずに書く必要があり、出力が何倍にも増える。
3. ファイルへのリンクだけを会話に置き、利用者が押して開く: 利用者が押すまで見えず、補足の文より先に見せられない。
4. 画像を見せる VS Code の拡張機能を足す: SVG と PNG は、VS Code が標準で絵として開く(前提3)。

## 理由

1. 利用者しか知らない事情: モックアップや図を見たいときは当然あり、今デスクトップアプリで使えている表現を VS Code で落としたくない。図と表は会話の中に、モックアップ・画像・SVG はエディタのタブに開く形で足りる(タスク 0197 の R8、2026-12-18)。
2. mermaid は、会話の画面が標準で図に描く形式で(前提2)、ファイルを作らずに会話の中で見せられる。
3. エディタのタブは、VS Code が標準で絵として開き(前提3)、AI が `code -r` で開けば、利用者は何も押さずに見られる。
