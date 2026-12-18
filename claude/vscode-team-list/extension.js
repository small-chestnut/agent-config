// VS Code の左に、チームの一覧を出す拡張機能。
// 並びの分かれ道は、同じフォルダの team_list.py が出すツリー(JSON)に全部ある。ここは、そのツリーを描くだけ。
// 仕様は docs/specs/team_list.py.md。(ADR 0200-1・0200-2)
const vscode = require("vscode");
const path = require("path");
const { execFile } = require("child_process");

const REFRESH_MS = 5000;
const OPEN_URI = "vscode://anthropic.claude-code/open?session=";
const EXPAND = {
  none: vscode.TreeItemCollapsibleState.None,
  collapsed: vscode.TreeItemCollapsibleState.Collapsed,
  expanded: vscode.TreeItemCollapsibleState.Expanded,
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

function toItem(node) {
  const item = new vscode.TreeItem(node.label, EXPAND[node.expand]);
  item.id = node.id;
  item.description = node.description;
  item.tooltip = node.tooltip;
  item.children = node.children.map(toItem);
  if (node.sessionId) {
    item.command = { command: "agentConfigTeamList.open", title: "会話のタブを開く", arguments: [node.sessionId] };
  }
  return item;
}

class TeamTree {
  constructor() {
    this.roots = [];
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

  async refresh(script) {
    if (this.running) return;
    this.running = true;
    try {
      const folder = (vscode.workspace.workspaceFolders || [])[0];
      const data = await loadTree(script, folder ? folder.uri.fsPath : "");
      this.roots = data.error ? [new vscode.TreeItem(data.error)] : data.nodes.map(toItem);
    } catch (error) {
      this.roots = [new vscode.TreeItem(`チームの一覧を読めません: ${error.message}`.split("\n")[0])];
    } finally {
      this.running = false;
    }
    this.changed.fire();
  }
}

function activate(context) {
  const script = path.join(context.extensionPath, "team_list.py");
  const tree = new TeamTree();
  const view = vscode.window.createTreeView("agentConfigTeamList", { treeDataProvider: tree });
  let timer;
  const refresh = () => tree.refresh(script);
  // 見えている間だけ、REFRESH_MS ごとに読み直す
  const sync = () => {
    clearInterval(timer);
    timer = undefined;
    if (view.visible) {
      refresh();
      timer = setInterval(refresh, REFRESH_MS);
    }
  };
  context.subscriptions.push(
    view,
    view.onDidChangeVisibility(sync),
    vscode.commands.registerCommand("agentConfigTeamList.refresh", refresh),
    vscode.commands.registerCommand("agentConfigTeamList.open", (sessionId) =>
      vscode.env.openExternal(vscode.Uri.parse(OPEN_URI + sessionId))),
    { dispose: () => clearInterval(timer) },
  );
  sync();
}

function deactivate() {}

module.exports = { activate, deactivate };
