// VS Code の左に、チームの一覧を出す拡張機能。
// 並びの分かれ道は、同じフォルダの team_list.py が出すツリー(JSON)に全部ある。ここは、そのツリーを描くだけ。
// 仕様は docs/specs/team_list.py.md。(ADR 0200-1・0200-2・0201-1)
const vscode = require("vscode");
const path = require("path");
const { execFile } = require("child_process");

const REFRESH_MS = 5000;
const FOLLOW_SETTING = "fileChangeFollower";
const FOLLOW_KEY = "includePatterns";
const FOLLOW_ENABLE = "fileChangeFollower.enable";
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

// 追うチームのフォルダを、開いたフォルダからの相対パス(/ 区切り)にする。外のフォルダなら絶対パスのまま。
function relativeFollowPath(folder) {
  return vscode.workspace.asRelativePath(vscode.Uri.file(folder), false).replace(/\\/g, "/");
}

function followPatterns(folder) {
  return [`${relativeFollowPath(folder)}/**`];
}

// ワークスペースの設定の includePatterns が、そのチームだけを追う値か
function isFollowing(folder) {
  const current = vscode.workspace.getConfiguration(FOLLOW_SETTING).inspect(FOLLOW_KEY).workspaceValue;
  const wanted = followPatterns(folder);
  return Array.isArray(current) && current.length === wanted.length && current.every((p, i) => p === wanted[i]);
}

function toItem(node) {
  const item = new vscode.TreeItem(node.label, EXPAND[node.expand]);
  item.id = node.id;
  item.description = node.description;
  item.tooltip = node.tooltip;
  item.children = node.children.map(toItem);
  if (node.follow) {
    item.follow = node.follow;
    item.contextValue = "team";
    if (isFollowing(node.follow)) item.iconPath = new vscode.ThemeIcon("eye");
  }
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

// 押した行のチームの書き換えだけを、File Change Follower でエディタに表示する。(ADR 0201-1)
async function followTeam(item, refresh) {
  const relative = relativeFollowPath(item.follow);
  if (path.isAbsolute(relative)) {
    vscode.window.showErrorMessage("開いたフォルダの外のチームは表示できません。そのリポジトリを VS Code で開いてください");
    return;
  }
  if (!(await vscode.commands.getCommands(true)).includes(FOLLOW_ENABLE)) {
    vscode.window.showErrorMessage("File Change Follower が入っていません");
    return;
  }
  await vscode.workspace.getConfiguration(FOLLOW_SETTING)
    .update(FOLLOW_KEY, followPatterns(item.follow), vscode.ConfigurationTarget.Workspace);
  await vscode.commands.executeCommand(FOLLOW_ENABLE);
  await refresh();
}

async function followAll(refresh) {
  await vscode.workspace.getConfiguration(FOLLOW_SETTING)
    .update(FOLLOW_KEY, undefined, vscode.ConfigurationTarget.Workspace);
  await refresh();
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
    vscode.commands.registerCommand("agentConfigTeamList.follow", (item) => followTeam(item, refresh)),
    vscode.commands.registerCommand("agentConfigTeamList.followAll", () => followAll(refresh)),
    { dispose: () => clearInterval(timer) },
  );
  sync();
}

function deactivate() {}

module.exports = { activate, deactivate };
