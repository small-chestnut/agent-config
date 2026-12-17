"""scripts/setup_dev_env.py が、pip と jscpd の取ってくるのがどちらも成功したときだけ成功するテスト。

subprocess.run を差し替えて main() を呼ぶので、本当に pip に入れたり jscpd を取ってきたりはしない。small。
実行(この階層で): python -m unittest tests/test_setup_dev_env.py
"""
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import lint
import setup_dev_env


def finished(*codes):
    """呼ばれた順に codes の終了コードを返す subprocess.run の差し替え。"""
    results = iter(codes)
    return mock.Mock(side_effect=lambda command, **kwargs: subprocess.CompletedProcess(command, next(results)))


class 環境構築のスクリプト(unittest.TestCase):
    def test_pipとjscpdの取ってくるのがどちらも成功すれば成功しjscpdはlintのコマンドと同じ版で取ってくる(self):
        run = finished(0, 0)
        with mock.patch.object(setup_dev_env.subprocess, "run", run):
            self.assertEqual(setup_dev_env.main(), 0)
        pip, jscpd = (call.args[0] for call in run.call_args_list)
        self.assertEqual(pip[1:], ["-m", "pip", "install", "-r", "requirements-dev.txt"])
        self.assertIn(f"jscpd@{lint.JSCPD_VERSION}", jscpd)

    def test_pipかjscpdの取ってくるのが失敗すれば失敗する(self):
        for codes in [(1,), (0, 1)]:
            with self.subTest(codes=codes), mock.patch.object(setup_dev_env.subprocess, "run", finished(*codes)):
                self.assertEqual(setup_dev_env.main(), 1)


if __name__ == "__main__":
    unittest.main()
