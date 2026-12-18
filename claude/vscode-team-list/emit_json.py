"""スクリプトの結果を、JSON にして標準出力に1行で出す。team_list.py と changed_files.py が使う。"""
import json
import sys


def emit(compute, error_types: tuple) -> int:
    """compute() の結果(辞書)を、UTF-8 の JSON 1行で出し、終了コード 0 を返す。
    error_types のどれかが起きたら、{"error": "<1行の理由>"} を出す(一覧に理由を出すため)。"""
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    try:
        result = compute()
    except error_types as e:
        result = {"error": " ".join(str(e).split())}
    print(json.dumps(result, ensure_ascii=False))
    return 0
