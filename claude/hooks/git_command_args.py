"""Bash・PowerShell のコマンドから git の引数を読む(PreToolUse フックが使う)。

シェルのリダイレクト(2>&1・> log.txt など)は、引数に数えない。
公開の関数の shell は、フックに渡る tool_name のまま。"PowerShell" なら PowerShell の読み方、ほかは Bash の読み方。
"""
import re
from pathlib import Path

POWERSHELL = "PowerShell"
SEPARATORS = re.compile(r"&&|\|\||[;|\n]")
VALUE_OPTIONS = ("-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env")
FOLDER_COMMANDS = ("cd", "chdir", "set-location", "sl", "pushd", "push-location", "popd",
                   "pop-location")
WHITESPACE = " \t\r\n"
QUOTED = "\0"  # 引用符かエスケープの中の字を、リダイレクトの演算子と見分けるために置き換える字
# Bash の Redirections・PowerShell の about_Redirection の演算子と、トークンの頭から演算子の前まで続けば演算子に含める字
OPERATOR = re.compile(r"<<<|<<|<>|<&|<|>>|>&|>")
STREAM = re.compile(r"[0-9]+|[&*]")


def _escape_char(shell: str | None) -> str:
    return "`" if shell == POWERSHELL else "\\"


def _escaped(segment: str, start: int, shell: str | None) -> tuple[str, int]:
    """start のエスケープの字がエスケープする1字と、その次の位置。改行をエスケープしたときは、改行ごと消す。"""
    if start + 1 >= len(segment):
        raise ValueError("エスケープする字が無い")
    for newline in ("\r\n", "\n"):
        if segment.startswith(newline, start + 1):
            return "", start + 1 + len(newline)
    return segment[start + 1], start + 2


def _quoted(segment: str, start: int, shell: str | None) -> tuple[str, int]:
    """start の引用符から閉じる引用符までの中身と、閉じる引用符の次の位置。閉じていなければ ValueError。

    Bash: ' の中はエスケープなし。" の中は \\" と \\\\ だけがエスケープ。
    PowerShell: ' の中は '' が ' 1字。" の中は ` が次の1字をエスケープし、"" が " 1字。\\ はふつうの字。
    """
    quote = segment[start]
    powershell = shell == POWERSHELL
    text = []
    i = start + 1
    while i < len(segment):
        c = segment[i]
        following = segment[i + 1:i + 2]
        if c == quote and powershell and following == quote:
            text.append(quote)
            i += 2
            continue
        if c == quote:
            return "".join(text), i + 1
        if quote == '"' and c == _escape_char(shell) and (following in ('"', "\\") or powershell and following):
            text.append(following)
            i += 2
            continue
        text.append(c)
        i += 1
    raise ValueError("引用符が閉じていない")


def _here_string(segment: str, start: int) -> tuple[str, int] | None:
    """start が PowerShell のヒア文字列の始まり(@' か @" の後ろが行の終わりまで空白だけ)なら、
    (中身, 閉じる '@ か "@ の次の位置)。ヒア文字列でなければ None。閉じる行が無ければ ValueError。"""
    quote = segment[start + 1:start + 2]
    if segment[start:start + 1] != "@" or quote not in ("'", '"'):
        return None
    line_end = segment.find("\n", start)
    if segment[start + 2:len(segment) if line_end < 0 else line_end].strip(" \t\r"):
        return None
    closing = quote + "@"
    line = line_end + 1
    while line_end >= 0:
        if segment.startswith(closing, line):
            return segment[line_end + 1:line - 1].rstrip("\r"), line + len(closing)
        next_end = segment.find("\n", line)
        if next_end < 0:
            break
        line = next_end + 1
    raise ValueError("ヒア文字列が閉じていない")


def _heredoc_word(command: str, start: int, shell: str | None) -> tuple[str, bool, int]:
    """start の << の、(閉じる語, <<- か, 語の次の位置)。語は _words と同じに引用符とエスケープを外す。"""
    i = start + 2
    dash = command[i:i + 1] == "-"
    i += dash
    while command[i:i + 1] in (" ", "\t"):
        i += 1
    word = []
    while i < len(command) and command[i] not in WHITESPACE + ";&|<>()":
        c = command[i]
        if c in "'\"":
            text, i = _quoted(command, i, shell)
        elif c == _escape_char(shell) and i + 1 < len(command):
            text, i = _escaped(command, i, shell)
        else:
            text, i = c, i + 1
        word.append(text)
    return "".join(word), dash, i


def _skip_heredocs(command: str, i: int, pending: list[tuple[str, bool]]) -> int:
    """改行の次の位置 i から、書いた順にヒアドキュメントの中身を飛ばし、閉じる行の次の位置を返す。

    閉じる語だけの行が見つからないヒアドキュメントは数えず、i のまま(その後ろもコマンドとして読む)。
    """
    for word, dash in pending:
        found = _closing_line_end(command, i, word, dash)
        if found is None:
            break
        i = found
    return i


def _closing_line_end(command: str, i: int, word: str, dash: bool) -> int | None:
    """i から数えて、閉じる語だけの行の次の位置。無ければ None。"""
    while i < len(command):
        end = command.find("\n", i)
        line = command[i:len(command) if end < 0 else end].rstrip("\r")
        i = len(command) if end < 0 else end + 1
        if (line.lstrip("\t") if dash else line) == word:
            return i
    return None


def _arithmetic_end(command: str, start: int) -> int:
    """start の (( から、(( と )) が釣り合って閉じる次の位置。閉じなければコマンドの終わり。"""
    depth = 0
    for i in range(start + 2, len(command)):
        if command[i] == "(":
            depth += 1
        elif command[i] == ")":
            if depth == 0 and command.startswith("))", i):
                return i + 2
            depth = max(depth - 1, 0)
    return len(command)


def _separator_length(command: str, i: int) -> int:
    """i が &&・||・;・|・改行なら、その長さ。そうでなければ 0。"""
    if command.startswith(("&&", "||"), i):
        return 2
    return 1 if command[i] in ";|\n" else 0


class _Splitter:
    """split_commands の読みかけの状態。"""

    def __init__(self, command: str, shell: str | None):
        self.command = command
        self.shell = shell
        self.segments: list[str] = []
        self.pending: list[tuple[str, bool]] = []  # 次の改行の後ろに中身が来るヒアドキュメントの (閉じる語, <<- か)
        self.arithmetic_end = 0  # この位置の手前は算術式の中で、<< をヒアドキュメントに数えない
        self.start = 0
        self.i = 0

    def run(self) -> list[str]:
        while self.i < len(self.command):
            self.step()
        self.segments.append(self.command[self.start:].strip())
        return self.segments

    def step(self) -> None:
        c = self.command[self.i]
        if c in "'\"":
            self.i = _quoted(self.command, self.i, self.shell)[1]
        elif c == _escape_char(self.shell):
            self.i = _escaped(self.command, self.i, self.shell)[1]
        elif self.shell == POWERSHELL:
            self.powershell()
        else:
            self.bash()

    def powershell(self) -> None:
        at_head = self.i == 0 or self.command[self.i - 1] in WHITESPACE + ";|&("
        here = _here_string(self.command, self.i) if at_head else None
        if here is None:
            self.separator()
        else:
            self.i = here[1]

    def bash(self) -> None:
        opening = self.i + (self.command[self.i] == "$")
        if self.command.startswith("((", opening) and self.command[self.i] in "$(":
            self.arithmetic_end = max(self.arithmetic_end, _arithmetic_end(self.command, opening))
        if self.i < self.arithmetic_end or not self.command.startswith("<<", self.i):
            self.separator()
        elif self.command.startswith("<<<", self.i):
            self.i += 3
        else:
            word, dash, self.i = _heredoc_word(self.command, self.i, self.shell)
            self.pending.append((word, dash))

    def separator(self) -> None:
        length = _separator_length(self.command, self.i)
        if length == 0:
            self.i += 1
            return
        self.segments.append(self.command[self.start:self.i].strip())
        self.i += length
        if self.command[self.i - 1] == "\n" and self.pending:
            self.i = _skip_heredocs(self.command, self.i, self.pending)
            self.pending = []
        self.start = self.i


def split_commands(command: str, *, shell: str | None) -> list[str]:
    """コマンドを、引用符とエスケープの外の &&・||・;・|・改行で区切る(前後の空白は除く)。

    Bash ではヒアドキュメントの中身を捨て(閉じる行が無ければ数えない・算術式の << は数えない)、
    PowerShell ではヒア文字列の中で区切らない。
    引用符・ヒア文字列が閉じていないか最後の字がエスケープの字なら、すべての区切りの字で区切る。
    """
    try:
        return _Splitter(command, shell).run()
    except ValueError:
        return [s.strip() for s in SEPARATORS.split(command)]


def _words(segment: str, shell: str | None) -> list[tuple[str, str]]:
    """shlex.split と同じにトークンに分け、トークンごとに (トークン, 引用符とエスケープの中の字を QUOTED にしたコピー)。"""
    words = []
    word, bare = [], []
    in_word = False
    i = 0
    while i < len(segment):
        c = segment[i]
        if c in WHITESPACE:
            if in_word:
                words.append(("".join(word), "".join(bare)))
                word, bare, in_word = [], [], False
            i += 1
            continue
        in_word = True
        if c in "'\"":
            text, i = _quoted(segment, i, shell)
        elif c == _escape_char(shell):
            text, i = _escaped(segment, i, shell)
            if not text:  # 改行をエスケープした行の続きは、トークンを始めない
                in_word = bool(word)
                continue
        elif shell == POWERSHELL and not word and not bare and (here := _here_string(segment, i)):
            text, i = here
        else:
            word.append(c)
            bare.append(c)
            i += 1
            continue
        word.append(text)
        bare.append(QUOTED * len(text))
    if in_word:
        words.append(("".join(word), "".join(bare)))
    return words


def _split_redirect(word: str, bare: str) -> tuple[str, bool] | None:
    """トークンにリダイレクトがあれば、(リダイレクトの前に残すトークン, 出力先が次のトークンか)。無ければ None。

    リダイレクトは最初の演算子からトークンの終わりまで(その中の演算子もみなリダイレクト)。
    """
    first = OPERATOR.search(bare)
    if first is None:
        return None
    start = 0 if STREAM.fullmatch(bare[:first.start()]) else first.start()
    *_, last = OPERATOR.finditer(bare, first.start())
    return word[:start], last.end() == len(bare)


def tokens_of(segment: str, *, shell: str | None) -> list[str]:
    """1つのコマンドを、空白と引用符でトークンに分け、リダイレクトと、離れて書いた出力先のトークンを除く。

    引用符とエスケープの外の < と > は、トークンの途中にあってもリダイレクトの始まりと読み、その前でトークンを切る。
    引用符かエスケープの中の < と > は、演算子に数えない(シェルが引数として渡すので)。
    """
    try:
        words = _words(segment, shell)
    except ValueError:
        words = [(w, w) for w in segment.split()]
    tokens = []
    rest = iter(words)
    for word, bare in rest:
        found = _split_redirect(word, bare)
        if found is None:
            tokens.append(word)
            continue
        kept, separate = found
        if kept:
            tokens.append(kept)
        if separate:
            next(rest, None)
    return tokens


def moves_folder(segments: list[str], *, shell: str | None) -> bool:
    """区切ったコマンドのどれかが、フォルダを移るコマンドか。"""
    for segment in segments:
        tokens = tokens_of(segment, shell=shell)
        if tokens and tokens[0].lower() in FOLDER_COMMANDS:
            return True
    return False


def _git_tokens(segment: str, shell: str | None) -> tuple[list[str], int] | None:
    """1つのコマンドが git なら、(トークン, サブコマンドの位置)。そうでなければ None。"""
    tokens = tokens_of(segment, shell=shell)
    if not tokens or Path(tokens[0]).name not in ("git", "git.exe"):
        return None
    i = 1
    while i < len(tokens) and tokens[i].startswith("-"):
        i += 2 if tokens[i] in VALUE_OPTIONS else 1
    return tokens, i


def git_options(segment: str, *, shell: str | None) -> list[str]:
    """1つのコマンドが git なら、サブコマンドの前の大域オプション(値も含む)。そうでなければ空。"""
    found = _git_tokens(segment, shell)
    return [] if found is None else found[0][1:found[1]]


def git_args(segment: str, *, shell: str | None) -> list[str] | None:
    """1つのコマンドが git なら、大域オプションを飛ばした、サブコマンドから後ろ。そうでなければ None。"""
    found = _git_tokens(segment, shell)
    return None if found is None else found[0][found[1]:]


def git_folder(segment: str, cwd: str, *, shell: str | None) -> str:
    """git が走るフォルダ。大域オプションの -C を cwd から順にたどる。"""
    found = _git_tokens(segment, shell)
    folder = Path(cwd)
    if found is None:
        return str(folder)
    tokens, end = found
    i = 1
    while i < end:
        if tokens[i] in VALUE_OPTIONS:
            if tokens[i] == "-C" and i + 1 < len(tokens):
                folder = folder / tokens[i + 1]
            i += 2
        else:
            i += 1
    return str(folder)
