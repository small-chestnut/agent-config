"""VS Code の会話の画面のセッションが利用者を待つとき、Windows の通知を出す(Claude Code の Notification・PreToolUse・Stop フック。ADR 0202-1)。

通知を出すのは、CLAUDE_CODE_ENTRYPOINT が claude-vscode で、前面のウィンドウが VS Code でないときの、次の3つの場面。
許可を求めた(Notification の permission_prompt)・選択肢で質問した(AskUserQuestion の PreToolUse)・
バックグラウンドの作業を待たずに返答を終えた(Stop)。通知を押すと、そのセッションの会話のタブを VS Code で開く。
標準出力に何も書かず、通知を出せなくても、終了コード 0 で終わる。(ADR 0142-2)
"""
import base64
import ctypes
import logging
import ntpath
import os
import subprocess
import sys
from urllib.parse import quote
from xml.sax.saxutils import escape, quoteattr

from hook_event import read_event

logger = logging.getLogger(__name__)

VSCODE_ENTRYPOINT = "claude-vscode"
VSCODE_EXE = "code.exe"
FALLBACK_HEADING = "Claude Code"
OPEN_URL = "vscode://anthropic.claude-code/open?session="
APP_ID = r"{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe"
PROCESS_QUERY_LIMITED_INFORMATION = 0x1000

PERMISSION_TEXT = "ツールの使用の許可を待っています"
QUESTION_TEXT = "質問への回答を待っています"
STOP_TEXT = "返答を終えて、入力を待っています"


def _body(event: dict) -> str | None:
    """フックの入力が、通知を出す3つの場面のどれかなら、その本文。どれでもなければ None。"""
    name = event.get("hook_event_name")
    if name == "Notification" and event.get("notification_type") == "permission_prompt":
        return PERMISSION_TEXT
    if name == "PreToolUse" and event.get("tool_name") == "AskUserQuestion":
        return QUESTION_TEXT
    if name == "Stop" and not event.get("background_tasks"):
        return STOP_TEXT
    return None


def toast_text(event: dict, entrypoint: str | None, foreground_is_vscode: bool) -> tuple[str, str] | None:
    """通知の(見出し, 本文)。通知を出さないときは None。"""
    if entrypoint != VSCODE_ENTRYPOINT or foreground_is_vscode:
        return None
    body = _body(event)
    if body is None:
        return None
    cwd = event.get("cwd")
    heading = ntpath.basename(str(cwd).rstrip("\\/")) if cwd else ""
    return heading or FALLBACK_HEADING, body


def toast_xml(heading: str, body: str, session_id: str) -> str:
    """Windows の通知の XML。押すと、session_id のセッションの会話のタブを VS Code で開く。"""
    launch = quoteattr(OPEN_URL + quote(session_id, safe=""))
    return (f'<toast activationType="protocol" launch={launch}><visual><binding template="ToastGeneric">'
            f"<text>{escape(heading)}</text><text>{escape(body)}</text></binding></visual></toast>")


def toast_script(heading: str, body: str, session_id: str) -> str:
    """通知を出す PowerShell のスクリプト。"""
    xml = toast_xml(heading, body, session_id).replace("'", "''")
    return "\n".join([
        "$null = [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime]",
        "$null = [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime]",
        "$xml = New-Object Windows.Data.Xml.Dom.XmlDocument",
        f"$xml.LoadXml('{xml}')",
        f"$app = '{APP_ID}'",
        ("[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($app)"
         ".Show([Windows.UI.Notifications.ToastNotification]::new($xml))"),
    ])


def foreground_is_vscode() -> bool:
    """前面のウィンドウが VS Code(Code.exe)か。"""
    user32, kernel32 = ctypes.windll.user32, ctypes.windll.kernel32
    kernel32.OpenProcess.restype = ctypes.c_void_p
    kernel32.OpenProcess.argtypes = [ctypes.c_uint32, ctypes.c_int, ctypes.c_uint32]
    kernel32.QueryFullProcessImageNameW.argtypes = [
        ctypes.c_void_p, ctypes.c_uint32, ctypes.c_wchar_p, ctypes.POINTER(ctypes.c_uint32)]
    kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
    window = user32.GetForegroundWindow()
    if not window:
        return False
    pid = ctypes.c_uint32()
    user32.GetWindowThreadProcessId(window, ctypes.byref(pid))
    process = kernel32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, 0, pid.value)
    if not process:
        return False
    try:
        size = ctypes.c_uint32(1024)
        path = ctypes.create_unicode_buffer(size.value)
        if not kernel32.QueryFullProcessImageNameW(process, 0, path, ctypes.byref(size)):
            return False
        return ntpath.basename(path.value).lower() == VSCODE_EXE
    finally:
        kernel32.CloseHandle(process)


def show_toast(heading: str, body: str, session_id: str) -> None:
    """通知を出す PowerShell を、終わりを待たずに起こす。"""
    script = toast_script(heading, body, session_id)
    encoded = base64.b64encode(script.encode("utf-16-le")).decode("ascii")
    subprocess.Popen(["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded],
                     creationflags=subprocess.CREATE_NO_WINDOW,
                     stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def main() -> int:
    if sys.platform != "win32":
        return 0
    event = read_event()
    if event is None:
        return 0
    entrypoint = os.environ.get("CLAUDE_CODE_ENTRYPOINT")
    try:
        foreground = entrypoint == VSCODE_ENTRYPOINT and foreground_is_vscode()
        text = toast_text(event, entrypoint, foreground)
        if text is not None:
            show_toast(*text, str(event.get("session_id") or ""))
    except Exception:  # 通知を出せなくても Claude の動きを止めない(ADR 0142-2)
        logger.exception("通知を出せなかった")
    return 0


if __name__ == "__main__":
    sys.exit(main())
