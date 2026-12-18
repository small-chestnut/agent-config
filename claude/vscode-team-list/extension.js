// VS Code の左に、チームの一覧を出し、前に出ている会話のセッションの書き換えを、会話の右のエディタに出す拡張機能。
// 並びと点の分かれ道は、同じフォルダの team_list.py が出すツリー(JSON)に全部ある。ここは、そのツリーを描くだけ。
// 仕様は docs/specs/team_list.py.md。(ADR 0200-1・0200-2・0201-2・0201-3)
const vscode = require("vscode");
const path = require("path");
const { execFile } = require("child_process");

const REFRESH_MS = 5000;
const BACKGROUND_REFRESH_MS = 30000; // 一覧が見えていない間(会話のタブを切り替えたときに、tabs を使うため)
const OPEN_URI = "vscode://anthropic.claude-code/open?session=";
const CHAT_VIEW_TYPE = "claudeVSCodePanel";
const DECORATION_SCHEME = "agent-config-team";
const PINNED_ID = "pinned"; // team_list.py の「ピン留め済み」の見出しの id
const DEBOUNCE_MS = 150;
const HIGHLIGHT_MS = 2000;
const MAX_REMEMBERED_FILES = 200;
const EXPAND = {
  none: vscode.TreeItemCollapsibleState.None,
  collapsed: vscode.TreeItemCollapsibleState.Collapsed,
  expanded: vscode.TreeItemCollapsibleState.Expanded,
};
// 点の色(ADR 0201-3)。unread は、dot が idle で、まだ読んでいない行
const DOTS = {
  orange: { color: "charts.orange", tooltip: "利用者を待っています" },
  gray: { color: "descriptionForeground", tooltip: "動いています" },
  unread: { color: "charts.blue", tooltip: "ターンが終わっています(未読)" },
};

function runPython(python, args) {
  return new Promise((resolve, reject) => {
    execFile(python, args, { encoding: "utf8", timeout: 20000, windowsHide: true },
      (error, stdout) => (error ? reject(error) : resolve(stdout)));
  });
}

// python を動かして、team_list.py の出力を読む。python が無ければ python3。
async function loadTree(script, folder) {
  const args = folder ? [script, folder] : [script];
  let stdout;
  try {
    stdout = await runPython("python", args);
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    stdout = await runPython("python3", args);
  }
  return JSON.parse(stdout);
}

// ---- 書き換えの見張りの、純粋な決まり ----

// フォルダからの相対パスの要素に、.git・node_modules、続いた .claude・worktrees(ほかのチームの worktree)があれば、開かない
function isSkipped(parts) {
  const lower = process.platform === "win32" ? parts.map((p) => p.toLowerCase()) : parts;
  if (lower.includes(".git") || lower.includes("node_modules")) return true;
  return lower.some((p, i) => p === ".claude" && lower[i + 1] === "worktrees");
}

// 前の中身と今の中身で、最初に違う行から最後に違う行まで(0 始まり)。前の中身が無ければ先頭
function changedLines(before, after) {
  if (before === undefined) return { start: 0, end: 0 };
  const a = before.split("\n");
  const b = after.split("\n");
  let start = 0;
  while (start < a.length && start < b.length && a[start] === b[start]) start++;
  let endA = a.length - 1;
  let endB = b.length - 1;
  while (endA >= start && endB >= start && a[endA] === b[endB]) {
    endA--;
    endB--;
  }
  const last = b.length - 1;
  return { start: Math.min(start, last), end: Math.max(Math.min(endB, last), Math.min(start, last)) };
}

// 前に出ているタブが会話のタブなら、その名前(末尾の空白を除く)とグループの列
function chatTab() {
  const tab = vscode.window.tabGroups.activeTabGroup.activeTab;
  const input = tab && tab.input;
  if (!(input instanceof vscode.TabInputWebview) || !String(input.viewType).endsWith(CHAT_VIEW_TYPE)) return null;
  return { name: tab.label.replace(/\s+$/, ""), column: tab.group.viewColumn };
}

// ---- チームの一覧 ----

class TeamTree {
  constructor(blankIcon) {
    this.blankIcon = blankIcon;
    this.roots = [];
    this.bySession = new Map(); // sessionId → TreeItem
    this.sessionsByTab = new Map(); // 会話のタブの名前 → その名前に合う行の sessionId の並び
    this.changed = new vscode.EventEmitter();
    this.onDidChangeTreeData = this.changed.event;
    this.running = false;
  }

  getTreeItem(element) {
    return element;
  }

  getChildren(element) {
    return element ? element.children : this.roots;
  }

  getParent(element) {
    return element.parent;
  }

  toItem(node, parent) {
    const item = new vscode.TreeItem(node.label, EXPAND[node.expand]);
    item.id = node.id;
    item.parent = parent;
    item.description = node.description;
    item.tooltip = node.tooltip;
    item.children = node.children.map((child) => this.toItem(child, item));
    if (node.sessionId) {
      item.sessionId = node.sessionId;
      item.dot = node.dot;
      item.updatedAt = node.updatedAt;
      item.pinned = Boolean(parent && parent.id === PINNED_ID);
      item.resourceUri = vscode.Uri.from({ scheme: DECORATION_SCHEME, path: `/${node.sessionId}` });
      item.iconPath = this.blankIcon; // 無いと、ファイルのアイコンが付く
      item.command = { command: "agentConfigTeamList.open", title: "会話のタブを開く", arguments: [node.sessionId] };
      this.bySession.set(node.sessionId, item);
      const title = tabTitle(node.label);
      this.sessionsByTab.set(title, [...(this.sessionsByTab.get(title) || []), node.sessionId]);
    }
    return item;
  }

  // 前に出ている会話のタブの名前に合う行。2つ以上あれば、利用者が最後に押した行、無ければ SE の行(ピン留め済みの下)。
  // どれも無ければ null(同じタスクの SE・PG・QA は、名前が長いと、タブの名前が同じになるため。ADR 0201-2)
  sessionForTab(name, lastPressed) {
    const ids = this.sessionsByTab.get(name) || [];
    if (ids.length <= 1) return ids[0] || null;
    if (ids.includes(lastPressed)) return lastPressed;
    return ids.find((id) => this.bySession.get(id).pinned) || null;
  }

  // 一覧を読み直して描き直し、読んだ出力を返す。前の読みが終わらないうちは、何もせず null
  async refresh(script) {
    if (this.running) return null;
    this.running = true;
    let data = null;
    try {
      const folder = (vscode.workspace.workspaceFolders || [])[0];
      data = await loadTree(script, folder ? folder.uri.fsPath : "");
      this.bySession = new Map();
      this.sessionsByTab = new Map();
      this.roots = data.error ? [new vscode.TreeItem(data.error)] : data.nodes.map((node) => this.toItem(node, undefined));
    } catch (error) {
      data = null;
      this.bySession = new Map();
      this.roots = [new vscode.TreeItem(`チームの一覧を読めません: ${error.message}`.split("\n")[0])];
    } finally {
      this.running = false;
    }
    this.changed.fire();
    return data;
  }
}

// 会話のタブに出る名前(team_list.py の tab_title と同じ。26文字以上は先頭の24文字に「…」)
function tabTitle(name) {
  return name.length <= 25 ? name : `${name.slice(0, 24)}…`;
}

// ---- 点の印(行の右の「●」。名前の文字も同じ色になる) ----

class Dots {
  constructor() {
    this.map = new Map(); // sessionId → FileDecoration
    this.changed = new vscode.EventEmitter();
    this.onDidChangeFileDecorations = this.changed.event;
  }

  provideFileDecoration(uri) {
    return uri.scheme === DECORATION_SCHEME ? this.map.get(uri.path.slice(1)) : undefined;
  }

  // readAt: sessionId → そのセッションを既読にした時刻。idle の行は、記録の更新が既読より後なら未読(青)、ほかは点なし
  update(items, readAt) {
    const before = new Set(this.map.keys());
    this.map = new Map();
    for (const [id, item] of items) {
      let kind = item.dot;
      if (kind === "idle") kind = item.updatedAt != null && item.updatedAt > (readAt.get(id) || 0) ? "unread" : null;
      const dot = DOTS[kind];
      if (!dot) continue;
      this.map.set(id, new vscode.FileDecoration("●", dot.tooltip, new vscode.ThemeColor(dot.color)));
    }
    const ids = new Set([...before, ...this.map.keys()]);
    this.changed.fire([...ids].map((id) => vscode.Uri.from({ scheme: DECORATION_SCHEME, path: `/${id}` })));
  }
}

// ---- 前に出ている会話のセッションの書き換えを、会話のタブの右に開く ----

class ChatFollower {
  constructor() {
    this.tabs = {}; // 会話のタブの名前 → フォルダ(見分けられなければ null)
    this.chat = null; // 最後に前に出た会話のタブ { name, column }
    this.folder = null; // 見張るフォルダ(見張らないなら null)
    this.paused = false;
    this.watcher = null;
    this.timers = new Map(); // ファイル → まとめて待つタイマー
    this.contents = new Map(); // ファイル → 前に開いたときの中身
    this.highlights = new Map(); // ファイル → 色を消すタイマー
    this.highlight = vscode.window.createTextEditorDecorationType({
      isWholeLine: true,
      backgroundColor: new vscode.ThemeColor("editor.findMatchHighlightBackground"),
    });
    this.status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 0);
    this.status.command = "agentConfigTeamList.toggleWatch";
  }

  setTabs(tabs) {
    this.tabs = tabs;
  }

  // 前に出ているタブが会話のタブなら、見張るフォルダを引き直す。会話のタブでなければ変えない
  update() {
    const chat = chatTab();
    if (chat) this.chat = chat;
    if (!this.chat) return;
    const folder = this.tabs[this.chat.name];
    this.watch(typeof folder === "string" ? folder : null);
  }

  watch(folder) {
    if (folder !== this.folder) {
      this.stop();
      this.folder = folder;
    }
    if (this.folder && !this.paused && !this.watcher) this.start(this.folder);
    this.showStatus();
  }

  start(folder) {
    const watcher = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(vscode.Uri.file(folder), "**/*"));
    const onChange = (uri) => this.schedule(folder, uri);
    this.watcher = vscode.Disposable.from(watcher, watcher.onDidChange(onChange), watcher.onDidCreate(onChange));
  }

  stop() {
    if (this.watcher) this.watcher.dispose();
    this.watcher = null;
    for (const timer of this.timers.values()) clearTimeout(timer);
    this.timers.clear();
    this.contents.clear();
  }

  toggle() {
    this.paused = !this.paused;
    if (this.paused) this.stop();
    this.watch(this.folder);
  }

  showStatus() {
    if (!this.folder || !this.chat) {
      this.status.hide();
      return;
    }
    this.status.text = `$(${this.paused ? "eye-closed" : "eye"}) ${this.chat.name}`;
    this.status.tooltip = this.paused
      ? "書き換えの表示を止めています。押すと、また始めます"
      : "このセッションの書き換えを、会話の右に表示しています。押すと、止めます";
    this.status.show();
  }

  // ファイルごとに DEBOUNCE_MS 待って、まとめる
  schedule(folder, uri) {
    const parts = path.relative(folder, uri.fsPath).split(path.sep);
    if (parts[0] === ".." || isSkipped(parts)) return;
    clearTimeout(this.timers.get(uri.fsPath));
    this.timers.set(uri.fsPath, setTimeout(() => {
      this.timers.delete(uri.fsPath);
      this.open(uri);
    }, DEBOUNCE_MS));
  }

  async open(uri) {
    try {
      if ((await vscode.workspace.fs.stat(uri)).type & vscode.FileType.Directory) return;
      const document = await vscode.workspace.openTextDocument(uri);
      const key = uri.toString();
      const text = document.getText();
      const before = this.contents.get(key);
      this.remember(key, text);
      if (before === text) return;
      const { start, end } = changedLines(before, text);
      const range = new vscode.Range(start, 0, end, 0);
      const editor = await vscode.window.showTextDocument(document, {
        viewColumn: this.chat.column + 1, preserveFocus: true, preview: true,
      });
      editor.revealRange(range, vscode.TextEditorRevealType.InCenter);
      this.flash(key, editor, range);
    } catch (error) {
      // 開けないファイル(バイナリ・消えたファイルなど)は飛ばす
    }
  }

  remember(key, text) {
    this.contents.delete(key);
    this.contents.set(key, text);
    if (this.contents.size > MAX_REMEMBERED_FILES) this.contents.delete(this.contents.keys().next().value);
  }

  // 変わった行に、HIGHLIGHT_MS だけ色を付ける
  flash(key, editor, range) {
    clearTimeout(this.highlights.get(key));
    editor.setDecorations(this.highlight, [range]);
    this.highlights.set(key, setTimeout(() => {
      this.highlights.delete(key);
      try {
        editor.setDecorations(this.highlight, []);
      } catch (error) {
        // 閉じたエディタ
      }
    }, HIGHLIGHT_MS));
  }

  dispose() {
    this.stop();
    for (const timer of this.highlights.values()) clearTimeout(timer);
    this.highlight.dispose();
    this.status.dispose();
  }
}

function activate(context) {
  const script = path.join(context.extensionPath, "team_list.py");
  const tree = new TeamTree(vscode.Uri.joinPath(context.extensionUri, "resources", "blank.svg"));
  const dots = new Dots();
  const follower = new ChatFollower();
  const view = vscode.window.createTreeView("agentConfigTeamList", { treeDataProvider: tree });
  const readAt = new Map(); // sessionId → そのセッションを既読にした時刻
  let lastPressed = null; // 利用者が一覧で最後に押した行の sessionId
  let started = false;
  let revealed = null; // 一覧で選んだ(reveal した)セッション
  let timer;

  // 前に出ている会話のセッションを、既読にし、一覧で選ばれた色にする
  const syncForeground = () => {
    const chat = chatTab();
    const id = chat && tree.sessionForTab(chat.name, lastPressed);
    if (!id) return;
    readAt.set(id, Date.now());
    const item = tree.bySession.get(id);
    if (item && view.visible && revealed !== id) {
      revealed = id;
      view.reveal(item, { select: true, focus: false }).then(undefined, () => { revealed = null; });
    }
  };
  const refresh = async () => {
    const data = await tree.refresh(script);
    if (!data) return;
    if (data.tabs) follower.setTabs(data.tabs);
    if (!started && data.nodes) {
      started = true; // 始まったときに、全部のセッションを既読にする
      for (const id of tree.bySession.keys()) readAt.set(id, Date.now());
    }
    follower.update();
    syncForeground();
    dots.update(tree.bySession, readAt);
  };
  const onTabChange = () => {
    follower.update();
    syncForeground();
    dots.update(tree.bySession, readAt);
  };
  // 一覧が見えている間は REFRESH_MS ごと、見えていない間は BACKGROUND_REFRESH_MS ごとに読み直す
  const sync = () => {
    clearInterval(timer);
    revealed = null;
    refresh();
    timer = setInterval(refresh, view.visible ? REFRESH_MS : BACKGROUND_REFRESH_MS);
  };
  context.subscriptions.push(
    view,
    follower,
    vscode.window.registerFileDecorationProvider(dots),
    view.onDidChangeVisibility(sync),
    vscode.window.tabGroups.onDidChangeTabs(onTabChange),
    vscode.window.tabGroups.onDidChangeTabGroups(onTabChange),
    vscode.commands.registerCommand("agentConfigTeamList.refresh", refresh),
    vscode.commands.registerCommand("agentConfigTeamList.open", (sessionId) => {
      lastPressed = sessionId;
      readAt.set(sessionId, Date.now());
      dots.update(tree.bySession, readAt);
      return vscode.env.openExternal(vscode.Uri.parse(OPEN_URI + sessionId));
    }),
    vscode.commands.registerCommand("agentConfigTeamList.toggleWatch", () => follower.toggle()),
    { dispose: () => clearInterval(timer) },
  );
  sync();
}

function deactivate() {}

module.exports = { activate, deactivate, isSkipped, changedLines, tabTitle };
