// VS Code の左に、チームの一覧(PL・タスクごとの SE・畳んだ PG と QA)を出す拡張機能。
// 仕様は docs/specs/team_list.py.md。(ADR 0200-1)
// 一覧の元は、同じフォルダの team_list.py の出力(JSON)。
const vscode = require("vscode");
const path = require("path");
const { execFile } = require("child_process");

const REFRESH_MS = 5000;
const OPEN_URI = "vscode://anthropic.claude-code/open?session=";
const BACKGROUND_TIP = "バックグラウンドで動いています。PL が止めるまで、会話の画面からは送れません";
const STATE_LABEL = { idle: "待機中", busy: "動作中" };

function runPython(python, script, folder) {
  return new Promise((resolve, reject) => {
    execFile(python, [script, folder], { encoding: "utf8", timeout: 20000, windowsHide: true },
      (error, stdout) => (error ? reject(error) : resolve(stdout)));
  });
}

// python を動かして、team_list.py の出力を読む。python が無ければ python3。
async function loadTeams(script, folder) {
  let stdout;
  try {
    stdout = await runPython("python", script, folder);
  } catch (error) {
    if (error.code !== "ENOENT") throw error;
    stdout = await runPython("python3", script, folder);
  }
  return JSON.parse(stdout);
}

function textItem(label) {
  return new vscode.TreeItem(label, vscode.TreeItemCollapsibleState.None);
}

function rowItem(row, id, description, tooltipLines) {
  const item = new vscode.TreeItem(row.name || row.sessionId.slice(0, 8), vscode.TreeItemCollapsibleState.None);
  item.id = id;
  item.description = description;
  const lines = [...tooltipLines];
  if (row.kind === "background") lines.push(BACKGROUND_TIP);
  item.tooltip = lines.join("\n") || row.name;
  item.iconPath = new vscode.ThemeIcon(row.kind === "background" ? "debug-disconnect" : "comment-discussion");
  item.command = { command: "agentConfigTeamList.open", title: "会話のタブを開く", arguments: [row.sessionId] };
  return item;
}

function groupItem(id, label, children, state) {
  const item = new vscode.TreeItem(label, state);
  item.id = id;
  item.children = children;
  return item;
}

function seDescription(team) {
  return team.waiting ? "利用者待ち" : team.status;
}

function teamNodes(team) {
  const children = [];
  if (team.se) {
    const tooltip = team.waiting ? [`利用者待ち: ${team.waiting}`] : [];
    children.push(rowItem(team.se, `se:${team.se.sessionId}`, seDescription(team), tooltip));
  }
  if (team.members.length > 0) {
    const members = team.members.map((m) => rowItem(m, `member:${m.sessionId}`, "", []));
    children.push(groupItem(`members:${team.task}`, `PG・QA(${members.length})`, members,
      vscode.TreeItemCollapsibleState.Collapsed));
  }
  return groupItem(`task:${team.task}`, team.task, children, vscode.TreeItemCollapsibleState.Expanded);
}

// team_list.py の出力から、一番上の並びを作る。
function buildRoots(data) {
  if (data.error) return [textItem(data.error)];
  const roots = data.pl.map((r) => rowItem(r, `pl:${r.sessionId}`, STATE_LABEL[r.state] || r.state, []));
  roots.push(...data.teams.map(teamNodes));
  if (data.others.length > 0) {
    const others = data.others.map((r) => rowItem(r, `other:${r.sessionId}`, "", []));
    roots.push(groupItem("others", `ほかの会話(${others.length})`, others,
      vscode.TreeItemCollapsibleState.Collapsed));
  }
  return roots;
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
    return element ? element.children || [] : this.roots;
  }

  async refresh(script) {
    if (this.running) return;
    this.running = true;
    try {
      const folder = (vscode.workspace.workspaceFolders || [])[0];
      if (!folder) {
        this.roots = [textItem("フォルダを開くと、チームが並びます")];
      } else {
        this.roots = buildRoots(await loadTeams(script, folder.uri.fsPath));
      }
    } catch (error) {
      this.roots = [textItem(`チームの一覧を読めません: ${error.message}`.split("\n")[0])];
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
