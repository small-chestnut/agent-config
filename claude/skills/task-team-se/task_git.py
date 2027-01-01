"""task-team の SE が、どのタスクでも同じに打つ git のコマンドの並び。

仕様は docs/specs/task_git.py.md。
使い方: 作業するリポジトリの worktree のフォルダで python task_git.py <サブコマンド> <引数>…
"""
import re
import subprocess
import sys
from itertools import combinations
from pathlib import Path, PurePosixPath
from typing import NamedTuple

EXIT_OK = 0
EXIT_FAILED = 1
EXIT_CONFLICT = 2
PUSH_ATTEMPTS = 5
DEFAULT_TICKET_FOLDER = "docs/tasks"
ADR_FOLDER = "docs/adr"
TICKET_NAME = re.compile(r"(\d{4})-")
ENGLISH_NAME = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")
NOT_FAST_FORWARD = ("fetch first", "non-fast-forward")
HEADING = "# "
LOCAL = "ローカル"


class GitResult(NamedTuple):
    returncode: int
    stdout: str
    stderr: str


class Stop(Exception):
    """済まなかったことと、最後に失敗した git の出力を持って止める。"""

    def __init__(self, message, result=None, code=EXIT_FAILED):
        output = (result.stdout + result.stderr).strip() if result else ""
        super().__init__(f"{message}\n{output}".strip())
        self.code = code


def run_git(args):
    done = subprocess.run(["git", *args], capture_output=True, check=False, encoding="utf-8", errors="replace")
    return GitResult(done.returncode, done.stdout, done.stderr)


def must(git, *args):
    result = git(list(args))
    if result.returncode != 0:
        raise Stop(f"git {' '.join(args)} が失敗した。", result)
    return result.stdout.strip()


class Repo:
    """git を走らせるものと、そのリポジトリのリモートと既定のブランチ。"""

    def __init__(self, git):
        if must(git, "status", "--porcelain", "--untracked-files=no"):
            raise Stop("コミットしていない変更があるので、git の操作をしていない。")
        self.git = git
        self.remote = find_remote(git)
        self.default = find_default_branch(git, self.remote)
        self.upstream = f"{self.remote}/{self.default}"

    def must(self, *args):
        return must(self.git, *args)

    def current_branch(self):
        """居るブランチ。detach で居るときは None。"""
        result = self.git(["symbolic-ref", "--quiet", "--short", "HEAD"])
        return result.stdout.strip() if result.returncode == 0 else None

    def has_local_branch(self, branch):
        return self.git(["show-ref", "--verify", "--quiet", f"refs/heads/{branch}"]).returncode == 0

    def remote_branches(self):
        """今リモートにあるブランチの名前と、その先端のコミット。"""
        lines = self.must("ls-remote", "--heads", self.remote).splitlines()
        pairs = (line.split("\t") for line in lines)
        return {ref.removeprefix("refs/heads/"): commit for commit, ref in pairs}

    def is_merged(self, commit):
        """commit が既定のブランチの履歴にあるか。"""
        return self.git(["merge-base", "--is-ancestor", commit, f"refs/remotes/{self.upstream}"]).returncode == 0

    def has_conflicts(self):
        return bool(self.must("ls-files", "--unmerged"))


def find_remote(git):
    remotes = must(git, "remote").splitlines()
    if not remotes:
        raise Stop("リモートが無い。")
    return "origin" if "origin" in remotes else remotes[0]


def find_default_branch(git, remote):
    head = f"refs/remotes/{remote}/HEAD"
    result = git(["symbolic-ref", "--quiet", head])
    if result.returncode != 0:
        git(["remote", "set-head", remote, "--auto"])
        result = git(["symbolic-ref", "--quiet", head])
    if result.returncode != 0:
        raise Stop(f"{remote} の既定のブランチが分からない。", result)
    return result.stdout.strip().removeprefix(f"refs/remotes/{remote}/")


def push(repo, delete=None):
    """このスクリプトの push は、すべてここを通る。強制の push の引数は作らない。(ADR 0179-1)

    delete が無ければ、HEAD を既定のブランチに push する。あれば、その名前のリモートのブランチを消す。
    """
    target = [f"HEAD:{repo.default}"] if delete is None else ["--delete", delete]
    return repo.git(["push", "--porcelain", repo.remote, *target])


def is_not_fast_forward(result):
    return any(line.startswith("!") and any(reason in line for reason in NOT_FAST_FORWARD)
               for line in result.stdout.splitlines())


def push_to_default(repo, commit):
    """既定のブランチの先端に移り、commit でコミットを作って push する。commit の返す値を返す。
    fast-forward でないと断られたら、fetch からやり直す。"""
    for _ in range(PUSH_ATTEMPTS):
        repo.must("fetch", repo.remote)
        repo.must("switch", "--detach", repo.upstream)
        value = commit()
        result = push(repo)
        if result.returncode == 0:
            return value
        if not is_not_fast_forward(result):
            raise Stop(f"{repo.default} に push できなかった。", result)
    raise Stop(f"{repo.default} への push が {PUSH_ATTEMPTS} 回とも断られた。", result)


def next_number(repo, folder):
    names = repo.must("-c", "core.quotePath=false", "log", "--full-history", "-m", "--format=", "--name-only",
                      "--relative", repo.upstream, "--", folder)
    numbers = [0]
    for name in filter(None, names.splitlines()):
        found = TICKET_NAME.match(str(PurePosixPath(name).relative_to(folder)))
        if found:
            numbers.append(int(found.group(1)))
    adr_names = repo.must("-c", "core.quotePath=false", "ls-tree", "--name-only", repo.upstream, f"{ADR_FOLDER}/")
    for name in filter(None, adr_names.splitlines()):
        found = TICKET_NAME.match(PurePosixPath(name).name)
        if found:
            numbers.append(int(found.group(1)))
    return f"{max(numbers) + 1:04d}"


def number_ticket(git, english_name, draft, folder=DEFAULT_TICKET_FOLDER, root=Path()):
    if not ENGLISH_NAME.fullmatch(english_name):
        raise Stop(f"英語の名前は、小文字の英字と数字をハイフンでつなぐ: {english_name}")
    with open(root / draft, encoding="utf-8-sig", newline="") as file:
        text = file.read()
    if not text.startswith(HEADING):
        raise Stop(f"下書きの1行目が「{HEADING}」で始まらない: {draft}")
    folder = Path(folder).as_posix()
    repo = Repo(git)
    branch = repo.current_branch()
    commit_before = repo.must("rev-parse", "HEAD")

    def commit_ticket():
        task = f"{next_number(repo, folder)}-{english_name}"
        ticket = f"{folder}/{task}.md"
        (root / folder).mkdir(parents=True, exist_ok=True)
        with open(root / ticket, "w", encoding="utf-8", newline="") as file:
            file.write(f"{HEADING}{task} {text.removeprefix(HEADING)}")
        repo.must("add", "--", ticket)
        repo.must("commit", "-m", f"{task}: チケットを作る")
        return task

    task = push_to_default(repo, commit_ticket)
    if branch is None:
        repo.must("switch", "--detach", commit_before)
    else:
        repo.must("switch", branch)
        if branch == repo.default:
            repo.must("pull", "--ff-only")
    print(task)


def switch_to_task_branch(repo, task):
    """タスクの作業ブランチに移る。移った先のブランチと、既定のブランチを取り込むかを返す。"""
    branch = f"claude/{task}"
    if repo.has_local_branch(branch):
        repo.must("switch", branch)
        return branch, True
    matches = [name for name in repo.remote_branches() if task in name]
    if len(matches) > 1:
        raise Stop(f"名前に {task} の入ったリモートのブランチが2つ以上ある: {', '.join(matches)}")
    if matches:
        repo.must("switch", "-c", matches[0], "--track", f"{repo.remote}/{matches[0]}")
        return matches[0], False
    repo.must("switch", "--no-track", "-c", branch, repo.upstream)
    return branch, False


def start_task(git, task):
    repo = Repo(git)
    previous = repo.current_branch()
    repo.must("fetch", repo.remote)
    branch, takes_default = switch_to_task_branch(repo, task)
    conflict = None
    if takes_default:
        merged = repo.git(["merge", "--no-edit", repo.upstream])
        if merged.returncode != 0:
            if not repo.has_conflicts():
                raise Stop(f"{repo.upstream} を取り込めなかった。", merged)
            conflict = merged
    print(f"移った: {branch}")
    if previous and previous not in (repo.default, branch):
        deleted = repo.git(["branch", "-d", previous])
        if deleted.returncode == 0:
            print(f"消した: {previous}")
        else:
            print(f"消せなかった: {previous}: {deleted.stderr.strip()}")
    if conflict:
        raise Stop(f"{repo.upstream} を取り込んでぶつかった。ぶつかりを直す。", conflict, EXIT_CONFLICT)


def merge_task(git, task):
    repo = Repo(git)
    branch = repo.current_branch()
    if branch in (None, repo.default):
        raise Stop("作業ブランチに居ないので、git の操作をしていない。")

    def merge():
        merged = repo.git(["merge", "--no-ff", "-m", f"{task}: 作業ブランチを既定のブランチにマージする", branch])
        if merged.returncode != 0:
            take_in_default(repo, branch, merged)
        return repo.must("rev-parse", "HEAD")

    print(push_to_default(repo, merge))


def take_in_default(repo, branch, merged):
    """ぶつかったマージをやめ、作業ブランチに既定のブランチを取り込んで、終了コード 2 で止める。"""
    if not repo.has_conflicts():
        raise Stop(f"{branch} をマージできなかった。", merged)
    repo.must("merge", "--abort")
    repo.must("switch", branch)
    taken = repo.git(["merge", "--no-edit", repo.upstream])
    if taken.returncode != 0 and not repo.has_conflicts():
        raise Stop(f"{repo.upstream} を取り込めなかった。", taken)
    raise Stop(f"マージがぶつかった。{branch} に {repo.upstream} を取り込んだので、ぶつかりを直す。",
               taken, EXIT_CONFLICT)


def work_branch_tips(repo, branch):
    """branch がある場所(ローカル・リモート)ごとの、先端を指すもの。"""
    tips = {}
    if repo.has_local_branch(branch):
        tips[LOCAL] = f"refs/heads/{branch}"
    remote_branches = repo.remote_branches()
    if branch in remote_branches:
        tips[repo.remote] = remote_branches[branch]
    return tips


def delete_at(repo, place, branch, local_flag):
    """place にある branch を消す。消せなかった理由(消せたら None)を返す。"""
    if place == LOCAL:
        result = repo.git(["branch", local_flag, branch])
    else:
        result = push(repo, delete=branch)
    return None if result.returncode == 0 else (result.stdout + result.stderr).strip()


def commits_lost_by_deleting(repo, tips):
    """消す場所の組み合わせごとの、消えるコミットの一覧(1行に「<短い id> <題>」)。

    消えるコミットは、消す場所の先端からたどれて、既定のブランチからも、残る場所の先端からもたどれないもの。
    """
    lost = {}
    for count in range(1, len(tips) + 1):
        for places in combinations(tips, count):
            gone = [tips[place] for place in places]
            kept = [tip for place, tip in tips.items() if place not in places]
            lost[places] = repo.must("log", "--format=%h %s", *gone, "--not", f"refs/remotes/{repo.upstream}", *kept)
    return lost


def delete_branch(git, branch):
    """既定のブランチにマージしたかに関わらず消し、既定のブランチに無いまま消えたコミットを出力に書く。(ADR 0211-1)"""
    repo = Repo(git)
    if branch == repo.default:
        raise Stop(f"{branch} は既定のブランチなので、消していない。")
    repo.must("fetch", repo.remote)
    repo.must("switch", "--detach", repo.upstream)
    tips = work_branch_tips(repo, branch)
    lost = commits_lost_by_deleting(repo, tips)
    deleted = []
    for place in tips:
        reason = delete_at(repo, place, branch, "-D")
        if reason is None:
            deleted.append(place)
            print(f"消した: {place}の {branch}")
        else:
            print(f"消せなかった: {place}の {branch}: {reason}")
    commits = lost.get(tuple(deleted))
    if commits:
        print(f"既定のブランチに無いまま消えたコミット(利用者への報告に、id と題を書く):\n{commits}")


def revert(repo, *args):
    result = repo.git(["revert", "--no-edit", *args])
    if result.returncode != 0:
        repo.git(["revert", "--abort"])
        raise Stop(f"{args[-1]} を revert できなかった。", result)


def revert_merge(git, merge_commit):
    repo = Repo(git)

    def commit_revert():
        revert(repo, "-m", "1", merge_commit)
        return repo.must("rev-parse", "HEAD")

    print(push_to_default(repo, commit_revert))


def reopen_task(git, branch, revert_commit, ticket_commit):
    repo = Repo(git)
    reopened = f"{branch}-reopen"
    repo.must("fetch", repo.remote)
    repo.must("switch", "--no-track", "-c", reopened, repo.upstream)
    revert(repo, revert_commit)
    revert(repo, ticket_commit)
    reasons = {}
    for place, tip in work_branch_tips(repo, branch).items():
        if place != LOCAL and not repo.is_merged(tip):
            reasons[place] = "マージしていない"
        else:
            reasons[place] = delete_at(repo, place, branch, "-d")
    current = reopened
    if reasons.get(LOCAL) is None:
        repo.must("branch", "-m", reopened, branch)
        current = branch
    print(f"移った: {current}")
    for place, reason in reasons.items():
        if reason is not None:
            print(f"消せなかった: {place}の {branch}: {reason}")


# サブコマンドごとの、受け持つ関数・引数の数・引数の書き方
COMMANDS = {
    "number-ticket": (number_ticket, 2, "<英語の名前> <下書きのファイル> [--dir <チケットのフォルダ>]"),
    "start-task": (start_task, 1, "<タスク名>"),
    "merge-task": (merge_task, 1, "<タスク名>"),
    "delete-branch": (delete_branch, 1, "<作業ブランチ>"),
    "revert-merge": (revert_merge, 1, "<マージのコミット>"),
    "reopen-task": (reopen_task, 3, "<作業ブランチ> <revert のコミット> <チケットを消したコミット>"),
}


def usage():
    lines = [f"  python task_git.py {name} {params}" for name, (_, _, params) in COMMANDS.items()]
    return "\n".join(["使い方:", *lines, "--dir のほかの「-」で始まる引数と、番号の無いタスク名は、受け取らない。"])


def parse(argv, root):
    """(受け持つ関数, 位置の引数, 名前の付いた引数)。引数が合わなければ None。"""
    if not argv or argv[0] not in COMMANDS:
        return None
    command, count, _ = COMMANDS[argv[0]]
    params, options = list(argv[1:]), {}
    if command is number_ticket:
        options["root"] = root
        if len(params) == count + 2 and params[count] == "--dir":
            options["folder"] = params.pop()
            params.pop()
    values = [*params, options.get("folder", "")]
    if len(params) != count or any(value.startswith("-") for value in values):
        return None
    # タスク名の形はリポジトリごとに違うので、どの形にもあるタスクの番号だけを確かめる
    if command in (start_task, merge_task) and not re.search(r"\d", params[0]):
        return None
    return command, params, options


def main(argv, git=run_git, root=Path()):
    parsed = parse(argv, root)
    if parsed is None:
        print(usage(), file=sys.stderr)
        return EXIT_FAILED
    command, params, options = parsed
    try:
        command(git, *params, **options)
    except Stop as stop:
        print(stop, file=sys.stderr)
        return stop.code
    except (OSError, UnicodeError) as error:
        print(f"ファイルを読み書きできなかった: {error}", file=sys.stderr)
        return EXIT_FAILED
    return EXIT_OK


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
