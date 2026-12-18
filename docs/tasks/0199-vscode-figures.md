# 0199-vscode-figures 図とモックアップを VS Code でも出す

ステータス: 設計レビュー中
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 設計の節に、図と表・モックアップと画像の出し方が書いてある)
- [ ] 2. VS Code で図とモックアップを出す規則の文を書く(依存: 1)(完了条件: 手順1のファイルがコミットされている)
- [ ] 3. VS Code の会話の画面で、図と表が会話に、モックアップがエディタのタブに絵で出るのを確かめる(依存: 2)(完了条件: 手順2の2つを利用者と確かめ、結果が「実装」の節にある)

## ゴール

VS Code の会話の画面でも、AI が図と表を会話の中に、モックアップ・画像・SVG をエディタのタブに出せるようにする。

範囲外: デスクトップアプリでの図とモックアップの出し方を変えること。

## 要件

0197-vscode-task-team から分けたタスク。要件の番号は 0197 のもの。`0197-vscode-task-team/` の SVG は、`git show 82f1f1b:docs/tasks/0197-vscode-task-team/<ファイル名>` で読める。

### R8 図とモックアップを VS Code でも出す

- 要件: VS Code で利用者が話す会話の画面でも、今のデスクトップアプリの会話の画面で使える表現(AI が出すモックアップ・図・画像・SVG・表など)を落とさない。図と表は会話の中に出し、モックアップ・画像・SVG は、AI がファイルに描いて VS Code のエディタのタブに開く形でよい。
- 決定者: 利用者
- なぜ: モックアップや図を見たいときは当然あり、ターミナルではそれができず、今ここで話せている表現を落とす形にはしたくないから。エディタのタブに開く形で足りると利用者が答えた。
- 受け入れ条件 R8-1: VS Code の会話の画面の中に、AI が出した図と表が、絵と表の形で出る。
- 受け入れ条件 R8-2: AI が描いたモックアップ・画像・SVG が、VS Code のエディタのタブに、コードでなく絵として開く。

### 分けたタスク

### 決まっていない問い

## 設計

### ADR

- 0199-1 VS Code の中では、図を mermaid のコードブロックで会話に出し、モックアップ・画像・SVG はファイルに描いて `code -r` でエディタのタブに開く(提案)。

### 調べた結果

この PC(VS Code 1.151.0・拡張機能 Claude Code 2.1.352)で、2026-12-18 に、拡張機能と VS Code の中のコードを読んで調べた。

1. 拡張機能の会話の画面(`~/.vscode/extensions/anthropic.claude-code-2.1.352-win32-x64/webview/index.js`)は、mermaid のコードブロック(```` ```mermaid ````)を、同梱の `webview/diagram.js` で図に描く。設定 `diagrams` は既定で有効(`diagramsEnabled` は `rowState.value.diagrams!==!1`)。描けないときは「This diagram couldn't be drawn. Showing its source.」と出してコードのまま出す(R8-1)。
2. 同じ画面は、Markdown の表を表に出す(`table: MarkdownTable`)。生の HTML は出さない(`skipHtml:!0`)。画像は、`data:` の URI のほかは「Image blocked」になり、ファイルのパスの画像は、押すとそのファイルを開くリンク(`PictureOfFile`)になる(R8-1・R8-2)。
3. VS Code 1.151 は、`*.{jpg,jpe,jpeg,png,bmp,gif,ico,webp,avif,svg}` を、組み込みの画像プレビュー(`imagePreview.previewEditor`、priority `builtin`)で開く(`resources/app/out/vs/workbench/workbench.desktop.main.js`)。この PC の利用者の設定(`%APPDATA%/Code/User/settings.json`)に、これを変える `workbench.editorAssociations` は無い(R8-2)。
4. デスクトップアプリの会話にある `show_widget`(HTML か SVG を会話の中に出す道具)と `SendUserFile` は、VS Code の中のセッションには無い(ADR 0197-1 の前提1と同じく、デスクトップアプリが渡す道具)。

### 置くファイルと名前・データ

- `claude/skills/draw-figure/SKILL.md` 10行目(「図は、会話の中に表示される形式(HTML か SVG)で出す。」)の下に、次の1行を足す(R8-1・R8-2、ADR 0199-1)。
  「- `show_widget` が道具に無ければ(VS Code の中)、図は mermaid のコードブロックで出し、mermaid で描けない図は SVG のファイルに描いて、`code -r <パス>` でエディタのタブに開く。(ADR 0199-1)」
- `claude/rules/CLAUDE.md` 37行目(「画面と印刷物に出るものが変わるときは、…補足の文より先に置く。」)の下に、次の1行を足す(R8-2、ADR 0199-1)。モックアップを描く場面と、報告に画面の画像を付ける場面の両方で読まれるのはこの行の所だけなので、skill `ui-mockup` でなくここに置く。足すのは1行で、デスクトップアプリで読む量もこの1行だけ増える(0197 の R9)。
  「- `show_widget` が道具に無ければ(VS Code の中)、そのモックアップと画像は SVG か PNG のファイルにし、補足の文を書く前に `code -r <パス>` でエディタのタブに開く。(ADR 0199-1)」

### 手順

1. SE が、ADR 0199-1 を「採用」にし、上の2行を書いてコミットする(R8-1・R8-2)。
2. 利用者と、VS Code の会話の画面で次を確かめる。結果は「実装」の節に書く。
   - 会話の画面の Claude に、mermaid で描ける図(例: 3つの箱と矢印の流れ図)と表を出すよう頼み、図が絵で、表が表で出る(R8-1)。
   - 会話の画面の Claude に、画面のモックアップを頼み、SVG のファイルが、エディタのタブに、コードでなく絵として開く(R8-2)。

### テスト一覧

規則の文を足すだけで、コードを変えないので、足すテストも消すテストも無い。

### サブタスクの前提

## 実装

## レビュー
