// VS Code の左に、チームの一覧と、話しているセッションが変えたファイルの一覧を出し、
// 前に出ている会話のセッションの書き換えを、会話の右のエディタに、始めたときとの差分で出す拡張機能。
// 並びと点の分かれ道は、同じフォルダの team_list.py が、変えたファイルの木は changed_files.py が出す JSON に全部ある。
// ここは、それを描くだけ。仕様は docs/specs/team_list.py.md・changed_files.py.md。(ADR 0200-1・0200-2・0201-2・0201-3・0201-4)
const vscode = require("vscode");
const path = require("path");
const { execFile } = require("child_process");

const REFRESH_MS = 5000;
const BACKGROUND_REFRESH_MS = 30000; // 一覧が見えていない間(会話のタブを切り替えたときに、tabs を使うため)
const OPEN_URI = "vscode://anthropic.claude-code/open?session=";
const NOT_OPENABLE_MESSAGE = "この会話は、消した後にまだ話しかけていません。デスクトップアプリで話しかけてください";
const CHAT_VIEW_TYPE = "claudeVSCodePanel";
const DECORATION_SCHEME = "agent-config-team";
const PINNED_ID = "pinned"; // team_list.py の「ピン留め済み」の見出しの id
const DEBOUNCE_MS = 150;
const CHANGED_REFRESH_MS = 1000;
const BASE_SCHEME = "agent-config-base";
const PENDING_KEY = "pendingOpen"; // 別のリポジトリの会話を開くために、ウィンドウのフォルダを入れ替えている間の覚え書き(ADR 0201-6)
const PENDING_TTL_MS = 60000;
const CHAT_TAB_WAIT_MS = 15000; // 開いた会話のタブが出るのを待つ長さ
const SHOW_TEAM_VIEW = "workbench.view.extension.agentConfigTeam"; // 左に「チーム」を出す
const FOCUS_GROUP_COMMANDS = [
  "workbench.action.focusFirstEditorGroup", "workbench.action.focusSecondEditorGroup",
  "workbench.action.focusThirdEditorGroup", "workbench.action.focusFourthEditorGroup",
  "workbench.action.focusFifthEditorGroup", "workbench.action.focusSixthEditorGroup",
  "workbench.action.focusSeventhEditorGroup", "workbench.action.focusEighthEditorGroup",
];
const NO_CHAT_MESSAGE = "会話のタブを開くと、そのセッションが変えたファイルが並びます";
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

// python でスクリプトを動かして、その出力(JSON)を読む。python が無ければ python3。
async function runScript(script, args) {
  let stdout;
  try {
    stdout = await runPython("python", [script, ...args]);
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    stdout = await runPython("python3", [script, ...args]);
  }
  return JSON.parse(stdout);
}

function loadTree(script, folder) {
  return runScript(script, folder ? [folder] : []);
}

// ---- 書き換えの見張りの、純粋な決まり ----

// フォルダからの相対パスの要素に、.git・node_modules、続いた .claude・worktrees(ほかのチームの worktree)があれば、開かない
function isSkipped(parts) {
  const lower = process.platform === "win32" ? parts.map((p) => p.toLowerCase()) : parts;
  if (lower.includes(".git") || lower.includes("node_modules")) return true;
  return lower.some((p, i) => p === ".claude" && lower[i + 1] === "worktrees");
}

// 前の中身と今の中身で、最初に違う行(0 始まり)。前の中身が無ければ先頭
function firstChangedLine(before, after) {
  if (before === undefined) return 0;
  const a = before.split("\n");
  const b = after.split("\n");
  let line = 0;
  while (line < a.length && line < b.length && a[line] === b[line]) line++;
  return Math.min(line, b.length - 1);
}

// パスを比べる形にする(区切りは /・終わりの区切りなし・大文字と小文字を区別しない)
function normalizePath(p) {
  return p.replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase();
}

// folder が、リポジトリ repo のフォルダか、その下か
function isInside(folder, repo) {
  const f = normalizePath(folder);
  const r = normalizePath(repo);
  return f === r || f.startsWith(`${r}/`);
}

// repo を1つ目にした、フォルダの並び(続くのは、今のフォルダのうち repo でないもの。今の順)
function foldersAfterSwitch(current, repo) {
  return [repo, ...current.filter((f) => normalizePath(f) !== normalizePath(repo))];
}

function sameFolders(a, b) {
  return a.length === b.length && a.every((f, i) => normalizePath(f) === normalizePath(b[i]));
}

// フォルダからの相対パス(区切りは /)
function relativePath(folder, uri) {
  return path.relative(folder, uri.fsPath).split(path.sep).join("/");
}

// 前に出ているタブが会話のタブなら、その名前(末尾の空白を除く)とグループの列
function isChatTab(tab) {
  const input = tab && tab.input;
  return input instanceof vscode.TabInputWebview && String(input.viewType).endsWith(CHAT_VIEW_TYPE);
}

function chatTab() {
  const tab = vscode.window.tabGroups.activeTabGroup.activeTab;
  if (!isChatTab(tab)) return null;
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
    this.account = ""; // 見出しの横に出す、今のアカウント。出力が error か読めなければ空(ADR 0204-1)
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
      item.repo = node.repo; // その行のリポジトリのパス
      item.openable = node.openable; // 偽なら、押しても開く会話が無い(消した後にまだ話しかけていない会話)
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
      this.account = !data.error && typeof data.account === "string" ? data.account : "";
    } catch (error) {
      data = null;
      this.account = "";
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

// ---- 話しているセッションが変えたファイルの一覧 ----

class ChangedTree {
  constructor(script, getName) {
    this.script = script;
    this.getName = getName; // 見張っている会話のタブの名前
    this.view = null;
    this.folder = null; // 見張るフォルダ
    this.base = null; // タスクを始めたときのコミット
    this.roots = [new vscode.TreeItem(NO_CHAT_MESSAGE)];
    this.byPath = new Map(); // フォルダからの相対パス → ファイルの TreeItem
    this.totals = { count: 0, added: 0, removed: 0 };
    this.changed = new vscode.EventEmitter();
    this.onDidChangeTreeData = this.changed.event;
    this.current = Promise.resolve();
    this.next = null;
    this.nextFolder = null;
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
    const isFolder = Array.isArray(node.children);
    const item = new vscode.TreeItem(node.label, isFolder ? EXPAND.expanded : EXPAND.none);
    item.id = `changed:${node.path}`;
    item.parent = parent;
    item.resourceUri = vscode.Uri.file(path.join(this.folder, ...node.path.split("/")));
    if (isFolder) {
      item.children = node.children.map((child) => this.toItem(child, item));
    } else {
      item.description = `+${node.added} −${node.removed}`;
      item.command = { command: "agentConfigTeamList.openChanged", title: "差分を開く", arguments: [node.path] };
      this.byPath.set(node.path, item);
    }
    return item;
  }

  // 見張るフォルダが変わった。null なら、見張っていない
  setFolder(folder) {
    this.folder = folder;
    this.base = null;
    this.byPath = new Map();
    this.roots = folder ? [] : [new vscode.TreeItem(NO_CHAT_MESSAGE)];
    this.totals = { count: 0, added: 0, removed: 0 };
    this.render();
    if (folder) this.refresh(folder);
  }

  // 見出しの説明。見張っていないときや、読めていないときは空
  describe() {
    const { count, added, removed } = this.totals;
    this.view.description = this.folder && this.base ? `${this.getName()} ${count}件 +${added} −${removed}` : "";
  }

  // 説明と木を描き直す(木を描き直すと、利用者が閉じたフォルダも開き直るので、変わったときだけ)
  render() {
    this.describe();
    this.changed.fire();
  }

  // changed_files.py を走らせて描き直す。前の読みが終わってから走り、まだ始まっていない読みがあれば、それに相乗りする
  refresh(folder) {
    if (this.next && this.nextFolder === folder) return this.next;
    const task = this.current.then(() => {
      this.next = null;
      return this.run(folder);
    });
    this.next = task;
    this.nextFolder = folder;
    this.current = task.catch(() => undefined);
    return task;
  }

  async run(folder) {
    let data;
    try {
      data = await runScript(this.script, [folder]);
    } catch (error) {
      data = { error: `変えたファイルを読めません: ${error.message}`.split("\n")[0] };
    }
    if (this.folder !== folder) return; // 読んでいる間に、見張るフォルダが替わった
    this.byPath = new Map();
    if (data.error) {
      this.base = null;
      this.roots = [new vscode.TreeItem(data.error)];
    } else {
      this.base = data.base;
      this.roots = data.nodes.map((node) => this.toItem(node, undefined));
      this.totals = { count: this.byPath.size, added: data.added, removed: data.removed };
    }
    this.render();
  }

  // 差分の左(始めたときの中身)を決めるコミット。まだ読んでいなければ読む。読めなければ null
  async baseFor(folder) {
    if (this.folder === folder && !this.base) await this.refresh(folder);
    return this.folder === folder ? this.base : null;
  }

  // 書き換わったファイルの行を、選ばれた色にする。一覧に無ければ、読み直してから。見えていない一覧は、見せない
  async revealFile(rel) {
    let item = this.byPath.get(rel);
    if (!item && this.folder) {
      await this.refresh(this.folder);
      item = this.byPath.get(rel);
    }
    if (item && this.view.visible) {
      this.view.reveal(item, { select: true, focus: false }).then(undefined, () => undefined);
    }
  }
}

// 差分の左: タスクを始めたときの中身。新しいファイルは空
class BaseContent {
  provideTextDocumentContent(uri) {
    const { folder, base, rel } = JSON.parse(uri.query);
    return new Promise((resolve) => {
      execFile("git", ["-c", "core.quotepath=false", "show", `${base}:./${rel}`],
        { cwd: folder, encoding: "utf8", maxBuffer: 64 * 1024 * 1024, timeout: 20000, windowsHide: true },
        (error, stdout) => resolve(error ? "" : stdout));
    });
  }
}

// ---- 前に出ている会話のセッションの書き換えを、会話のタブの右に、差分で開く ----

class ChatFollower {
  constructor(changed) {
    this.changedTree = changed;
    this.tabs = {}; // 会話のタブの名前 → フォルダ(見分けられなければ null)
    this.chat = null; // 最後に前に出た会話のタブ { name, column }
    this.folder = null; // 見張るフォルダ(見張らないなら null)
    this.paused = false;
    this.isUsable = () => true; // 会話のタブの名前が、このウィンドウで使えるセッションのものか(activate が決める)
    this.watcher = null;
    this.timers = new Map(); // ファイル → まとめて待つタイマー
    this.refreshTimer = null; // 変えたファイルの一覧を読み直すタイマー
    this.contents = new Map(); // ファイル → 前に開いたときの中身
    this.status = vscode.window.createStatusBarItem(vscode.StatusBarAlignment.Left, 0);
    this.status.command = "agentConfigTeamList.toggleWatch";
  }

  setTabs(tabs) {
    this.tabs = tabs;
  }

  get name() {
    return this.chat ? this.chat.name : "";
  }

  // 前に出ているタブが会話のタブなら、見張るフォルダを引き直す。会話のタブでなければ変えない
  update() {
    const chat = chatTab();
    if (chat && this.isUsable(chat.name)) this.chat = chat;
    if (!this.chat) return;
    const folder = this.tabs[this.chat.name];
    this.watch(typeof folder === "string" ? folder : null);
  }

  watch(folder) {
    if (folder !== this.folder) {
      this.stop();
      this.folder = folder;
      this.changedTree.setFolder(folder);
    }
    if (this.folder && !this.paused && !this.watcher) this.start(this.folder);
    this.showStatus();
  }

  start(folder) {
    const watcher = vscode.workspace.createFileSystemWatcher(new vscode.RelativePattern(vscode.Uri.file(folder), "**/*"));
    const onChange = (uri) => this.schedule(folder, uri, true);
    this.watcher = vscode.Disposable.from(
      watcher, watcher.onDidChange(onChange), watcher.onDidCreate(onChange),
      watcher.onDidDelete((uri) => this.schedule(folder, uri, false)));
  }

  stop() {
    if (this.watcher) this.watcher.dispose();
    this.watcher = null;
    for (const timer of this.timers.values()) clearTimeout(timer);
    this.timers.clear();
    clearTimeout(this.refreshTimer);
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

  // ファイルごとに DEBOUNCE_MS 待って開き、変えたファイルの一覧は CHANGED_REFRESH_MS 待って、まとめて読み直す
  schedule(folder, uri, open) {
    const parts = path.relative(folder, uri.fsPath).split(path.sep);
    if (parts[0] === ".." || isSkipped(parts)) return;
    clearTimeout(this.refreshTimer);
    this.refreshTimer = setTimeout(() => this.changedTree.refresh(folder), CHANGED_REFRESH_MS);
    if (!open) return;
    clearTimeout(this.timers.get(uri.fsPath));
    this.timers.set(uri.fsPath, setTimeout(() => {
      this.timers.delete(uri.fsPath);
      this.open(uri);
    }, DEBOUNCE_MS));
  }

  // 書き換わったファイル。前に開いたときの中身と違えば、差分で開き、最初に違う行を真ん中に出す
  async open(uri) {
    try {
      if ((await vscode.workspace.fs.stat(uri)).type & vscode.FileType.Directory) return;
      const document = await vscode.workspace.openTextDocument(uri);
      const key = uri.toString();
      const text = document.getText();
      const before = this.contents.get(key);
      this.remember(key, text);
      if (before === text) return;
      await this.show(uri, firstChangedLine(before, text));
    } catch (error) {
      // 開けないファイル(バイナリ・消えたファイルなど)は飛ばす
    }
  }

  // 「変えたファイル」の行を押したとき
  async openFile(rel) {
    if (!this.folder) return;
    try {
      await this.show(vscode.Uri.file(path.join(this.folder, ...rel.split("/"))), undefined);
    } catch (error) {
      // 消えたファイルなど
    }
  }

  // タスクを始めたときの中身との差分を、会話のタブのグループの右に、注意を移さずにプレビューで開く。
  // git で始めたときが分からなければ、ファイルをそのまま開く
  async show(uri, line) {
    const folder = this.folder;
    const column = this.chat ? this.chat.column + 1 : vscode.ViewColumn.Beside;
    const base = await this.changedTree.baseFor(folder);
    const options = { viewColumn: column, preserveFocus: true, preview: true };
    if (base) {
      const rel = relativePath(folder, uri);
      const left = vscode.Uri.from({ scheme: BASE_SCHEME, path: `/${rel}`, query: JSON.stringify({ folder, base, rel }) });
      await vscode.commands.executeCommand("vscode.diff", left, uri, `${path.basename(uri.fsPath)}(タスクを始めたときから)`, options);
      this.changedTree.revealFile(rel);
    } else {
      await vscode.window.showTextDocument(uri, options);
    }
    if (line !== undefined) await this.placeCursor(uri, line);
  }

  // 開いたファイルの側のエディタの選択を、変わった行の先頭に置き、真ん中に出す(エディタの上の道筋に、どの関数の中かが出る)
  async placeCursor(uri, line) {
    for (let attempt = 0; attempt < 5; attempt++) {
      const editor = vscode.window.visibleTextEditors.find((e) => e.document.uri.toString() === uri.toString());
      if (editor) {
        const position = new vscode.Position(line, 0);
        editor.selection = new vscode.Selection(position, position);
        editor.revealRange(new vscode.Range(position, position), vscode.TextEditorRevealType.InCenter);
        return;
      }
      await new Promise((resolve) => setTimeout(resolve, 60));
    }
  }

  remember(key, text) {
    this.contents.delete(key);
    this.contents.set(key, text);
    if (this.contents.size > MAX_REMEMBERED_FILES) this.contents.delete(this.contents.keys().next().value);
  }

  dispose() {
    this.stop();
    this.status.dispose();
  }
}

// ウィンドウのフォルダの絶対パス(1つ目から)
function windowFolders() {
  return (vscode.workspace.workspaceFolders || []).map((folder) => folder.uri.fsPath);
}

// そのリポジトリの会話は、このウィンドウの1つ目のフォルダのリポジトリなら、会話のタブに開ける(ADR 0201-6)
function inWindowRepo(repo) {
  const first = windowFolders()[0];
  return Boolean(first) && isInside(first, repo);
}

// 会話のタブのあるグループの番号(前に出ている会話のタブのグループを先に。無ければ null)
function chatColumn() {
  const groups = vscode.window.tabGroups.all;
  const group = groups.find((g) => isChatTab(g.activeTab)) || groups.find((g) => g.tabs.some(isChatTab));
  return group ? group.viewColumn : null;
}

// 入れ替える前の画面の形: エディタのグループの並び・会話のタブのグループの番号・
// ほかのグループごとに、開いていたテキストのファイル(差分は左右の URI)と前に出ていたもの。(ADR 0201-6)
async function captureScreen() {
  const column = chatColumn();
  const groups = [];
  for (const group of vscode.window.tabGroups.all) {
    if (group.viewColumn === column) continue;
    const items = [];
    let active = null;
    for (const tab of group.tabs) {
      const input = tab.input;
      let item = null;
      if (input instanceof vscode.TabInputText) item = { uri: input.uri.toString() };
      else if (input instanceof vscode.TabInputTextDiff) {
        item = { original: input.original.toString(), uri: input.modified.toString(), label: tab.label };
      }
      if (!item) continue;
      if (tab === group.activeTab) active = items.length;
      items.push(item);
    }
    if (items.length) groups.push({ column: group.viewColumn, items, active });
  }
  const layout = await vscode.commands.executeCommand("vscode.getEditorLayout");
  return { layout, chatColumn: column, groups };
}

// 覚えた画面の形を戻す: 左に「チーム」・グループの並び・各グループのファイル(前に出ていたものを最後に開く)。
// 1つ戻せなくても、残りは戻す
async function restoreScreen(screen) {
  const attempt = async (step) => {
    try {
      await step();
    } catch (error) {
      // 消えたファイルなど
    }
  };
  await attempt(() => vscode.commands.executeCommand(SHOW_TEAM_VIEW));
  if (!screen) return;
  if (screen.layout) await attempt(() => vscode.commands.executeCommand("vscode.setEditorLayout", screen.layout));
  for (const group of screen.groups || []) {
    const options = { viewColumn: group.column, preview: false, preserveFocus: true };
    const order = group.items.map((item, i) => [item, i]).sort((a, b) => (a[1] === group.active) - (b[1] === group.active));
    for (const [item] of order) {
      await attempt(() => (item.original
        ? vscode.commands.executeCommand("vscode.diff", vscode.Uri.parse(item.original), vscode.Uri.parse(item.uri), item.label, options)
        : vscode.window.showTextDocument(vscode.Uri.parse(item.uri), options)));
    }
  }
}

function findChatTab(name) {
  for (const group of vscode.window.tabGroups.all) {
    const tab = group.tabs.find((t) => isChatTab(t) && t.label.replace(/\s+$/, "") === name);
    if (tab) return tab;
  }
  return null;
}

// 名前の会話のタブが出るのを、timeoutMs まで待つ。出なければ null
function waitForChatTab(name, timeoutMs) {
  const existing = findChatTab(name);
  if (existing) return Promise.resolve(existing);
  return new Promise((resolve) => {
    const finish = (tab) => {
      clearTimeout(timer);
      subscription.dispose();
      resolve(tab);
    };
    const timer = setTimeout(() => finish(null), timeoutMs);
    const subscription = vscode.window.tabGroups.onDidChangeTabs(() => {
      const tab = findChatTab(name);
      if (tab) finish(tab);
    });
  });
}

// 開いた会話のタブを、覚えたグループへ動かす(Claude Code の拡張機能は、会話の URI を開くグループを選べず、
// 会話のタブのあるグループか、新しいグループに開くため)。前に出ていなければ、前に出してから動かす
async function moveChatTab(tab, column) {
  if (tab.group.viewColumn === column) return;
  if (tab.group.activeTab !== tab) {
    const index = tab.group.tabs.indexOf(tab);
    const focus = FOCUS_GROUP_COMMANDS[tab.group.viewColumn - 1];
    if (!focus || index < 0 || index > 8) return;
    await vscode.commands.executeCommand(focus);
    await vscode.commands.executeCommand(`workbench.action.openEditorAtIndex${index + 1}`);
  }
  await vscode.commands.executeCommand("moveActiveEditor", { to: "position", by: "group", value: column });
}

// 別のリポジトリの会話の行を押した。開く会話と並べ替えた後のフォルダの並びと、画面の形を覚え、ウィンドウのフォルダを入れ替える。
// 1つ目のフォルダが変わると、VS Code が拡張機能を読み直すので、開くのは resumePending
async function switchWindow(context, item) {
  const current = windowFolders();
  const folders = foldersAfterSwitch(current, item.repo);
  const index = current.findIndex((f) => normalizePath(f) === normalizePath(item.repo));
  const head = index < 0 ? [] : current.slice(0, index);
  const screen = await captureScreen();
  await context.globalState.update(PENDING_KEY, {
    sessionId: item.sessionId, tabName: tabTitle(item.label), repo: item.repo, folders, screen, at: Date.now(),
  });
  const ok = vscode.workspace.updateWorkspaceFolders(
    0, index < 0 ? 0 : index + 1, { uri: vscode.Uri.file(item.repo) }, ...head.map((f) => ({ uri: vscode.Uri.file(f) })));
  if (!ok) {
    await context.globalState.update(PENDING_KEY, undefined);
    vscode.window.showErrorMessage(`${path.basename(item.repo)} に切り替えられませんでした`);
  }
}

// 拡張機能が始まったとき、覚え書きがあり、自分のウィンドウのフォルダの並びがそれと同じなら、覚えた画面の形を戻してから、その会話を開き、
// 覚えたグループへ動かす(読み直すと VS Code が左をエクスプローラに戻し、エディタのグループも無くなるため)。
// 並びが違うウィンドウは触らない(全部のウィンドウで共有されるため)。60秒を過ぎたものは、開かずに消す
async function resumePending(context) {
  const pending = context.globalState.get(PENDING_KEY);
  if (!pending) return;
  const valid = typeof pending.sessionId === "string" && Array.isArray(pending.folders) && typeof pending.at === "number";
  if (!valid || Date.now() - pending.at > PENDING_TTL_MS) {
    await context.globalState.update(PENDING_KEY, undefined);
    return;
  }
  if (!sameFolders(windowFolders(), pending.folders)) return;
  await context.globalState.update(PENDING_KEY, undefined);
  await restoreScreen(pending.screen);
  await vscode.env.openExternal(vscode.Uri.parse(OPEN_URI + pending.sessionId));
  const column = pending.screen && pending.screen.chatColumn;
  if (column && typeof pending.tabName === "string") {
    const tab = await waitForChatTab(pending.tabName, CHAT_TAB_WAIT_MS);
    if (tab) await moveChatTab(tab, column);
  }
}

function activate(context) {
  const script = path.join(context.extensionPath, "team_list.py");
  const releaseScript = path.join(context.extensionPath, "release_desktop_process.py");
  const tree = new TeamTree(vscode.Uri.joinPath(context.extensionUri, "resources", "blank.svg"));
  const dots = new Dots();
  const changed = new ChangedTree(path.join(context.extensionPath, "changed_files.py"), () => follower.name);
  const follower = new ChatFollower(changed);
  const view = vscode.window.createTreeView("agentConfigTeamList", { treeDataProvider: tree });
  const changedView = vscode.window.createTreeView("agentConfigChanged", { treeDataProvider: changed });
  changed.view = changedView;
  tree.onDidChangeTreeData(() => { view.description = tree.account; });
  follower.isUsable = (name) => {
    const id = tree.sessionForTab(name, lastPressed);
    const item = id && tree.bySession.get(id);
    return !item || !item.repo || inWindowRepo(item.repo);
  };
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
  // VS Code で話した会話の、デスクトップアプリ側の待っているプロセスを止める。結果は使わず、失敗しても一覧を止めない。前の実行が終わるまで次を動かさない。(ADR 0205-5)
  let releasing = false;
  const releaseDesktop = () => {
    if (releasing) return;
    releasing = true;
    runScript(releaseScript, []).then(undefined, () => undefined).finally(() => { releasing = false; });
  };
  const refresh = async () => {
    releaseDesktop();
    const data = await tree.refresh(script);
    if (!data) return;
    if (data.tabs) follower.setTabs(data.tabs);
    if (!started && data.nodes) {
      started = true; // 始まったときに、全部のセッションを既読にする
      for (const id of tree.bySession.keys()) readAt.set(id, Date.now());
    }
    follower.update();
    changed.describe();
    syncForeground();
    dots.update(tree.bySession, readAt);
  };
  const onTabChange = () => {
    follower.update();
    changed.describe();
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
    changedView,
    follower,
    vscode.workspace.registerTextDocumentContentProvider(BASE_SCHEME, new BaseContent()),
    vscode.window.registerFileDecorationProvider(dots),
    view.onDidChangeVisibility(sync),
    vscode.window.tabGroups.onDidChangeTabs(onTabChange),
    vscode.window.tabGroups.onDidChangeTabGroups(onTabChange),
    vscode.commands.registerCommand("agentConfigTeamList.refresh", refresh),
    vscode.commands.registerCommand("agentConfigTeamList.open", (sessionId) => {
      const item = tree.bySession.get(sessionId);
      if (item && item.openable === false) {
        return vscode.window.showInformationMessage(NOT_OPENABLE_MESSAGE);
      }
      lastPressed = sessionId;
      readAt.set(sessionId, Date.now());
      dots.update(tree.bySession, readAt);
      if (item && item.repo && !inWindowRepo(item.repo)) return switchWindow(context, item);
      return vscode.env.openExternal(vscode.Uri.parse(OPEN_URI + sessionId));
    }),
    vscode.commands.registerCommand("agentConfigTeamList.toggleWatch", () => follower.toggle()),
    vscode.commands.registerCommand("agentConfigTeamList.openChanged", (rel) => follower.openFile(rel)),
    { dispose: () => clearInterval(timer) },
  );
  changed.render();
  sync();
  resumePending(context);
}

function deactivate() {}

module.exports = { activate, deactivate, isSkipped, firstChangedLine, tabTitle, normalizePath, isInside, foldersAfterSwitch, sameFolders };
