# block_session_in_git_worktree.py

## 振る舞い

- `start_session` を使う前に、`cwd` が、信頼の記録の無い git の worktree の中にあれば、`use_worktree` の値に関わらず止めて、新しいタスクの worktree は、`cwd` を渡さないかリポジトリ本体のフォルダにして、`use_worktree: true` でアプリに作らせるよう返す。(ADR 0215-1)
- 止めたときに返す文は、アプリがほかのタスクのフォルダを使い回しても、そのまま使うことと、アプリが作った worktree なのに止まったら、利用者に伝えることも言う。(ADR 0215-1)
- git の worktree は、`cwd` から親へたどって最初に見つかる `.git` が、ファイルで、リポジトリの `worktrees` の下を指すもの。`.git` がフォルダのもの(リポジトリ本体)・サブモジュール・git の外のフォルダは、worktree に数えない。
- 信頼の記録は、`.claude.json` の `projects` で、`cwd` から worktree のいちばん上のフォルダまでのどれかの `hasTrustDialogAccepted` が `true` のもの。パスは、区切り(`/` と `\`)と、Windows では大文字と小文字も、同じに扱う。(ADR 0215-1)
- `.claude.json` は、環境変数 `CLAUDE_CONFIG_DIR` があればその下、無ければホームのフォルダの下のものを読む。無いか、読めないか、形が違えば、止めない。
- `cwd` の頭の `~` は、ホームのフォルダに読み替える。
- `cwd` が無いとき・この PC の外で開始するとき(`host` があるか、`target` が `local` でないとき)は、止めない。
- `git worktree add` は、どの形でも止めない。(ADR 0215-1)
