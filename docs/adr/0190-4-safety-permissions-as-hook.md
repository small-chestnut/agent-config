# 0190-4 取り返しのつかない操作を止める permissions の規則は、プラグインの PreToolUse のフックにする

状態: 採用
日付: 2026-12-17
対象: 全体
決定者: Claude

## 前提

1. プラグインの部品に、permissions は無い(https://code.claude.com/docs/en/plugins/manifest-reference.md)。公式の手引きは、毎回守らせる規則はフックにすると書く(https://code.claude.com/docs/en/plugins/components.md)。
2. PreToolUse のフックは、`permissionDecision` の `deny` でツールの実行を止め、`ask` で利用者に聞かせられる(https://code.claude.com/docs/en/hooks.md)。
3. ほかのリポジトリには、`claude/project-settings.json` の deny 44個と ask 4個を、`copy_into_repo.py` で写していた。

## 決めたこと

`project-settings.json` の deny と ask を、プラグインのフック `block_irreversible_operations.py` の判定にし、`project-settings.json` を消す。

## 捨てた案

1. permissions は、リポジトリの `.claude/settings.json` に人が足す: 要件 R2 の受け入れ条件 R2-1(プラグインのインストールだけ)に反する。

## 理由

1. 要件 R2-1。
2. allow(`trash` を聞かずに通す)は、操作を止める規則でなく、無くても安全は損なわれないので、フックにしない。
3. 利用者の PC の permissions(`owner/user-settings.json`)は、利用者の安全設定なので変えない。フックと重なるが、どちらも止める向きなので、食い違いは無い。
