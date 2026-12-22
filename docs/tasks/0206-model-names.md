# 0206-model-names モデルの指定から版を除く

ステータス: 実装レビュー済み
PC: Reo-Desktop

## 進捗

- 利用者待ち: なし
- [x] 1. やり方を決める(完了条件: 設計の節と ADR 0206-1 が書いてある)
- [x] 2. PL の手順のモデルの指定を、版を書かない形に直す(依存: 1)(完了条件: skill `task-team-lead` のモデルの2行に版が無い)
- [x] 3. 規則の1行を読ませるスクリプトの既定のモデルを、最新の Opus にする(依存: 1)(完了条件: 既定のモデルが `opus` で、仕様とテストが合っている)
- [x] 4. 配るファイルにモデルの版を書かないテストを足す(依存: 2・3)(完了条件: テストが通る)

## ゴール

task-team の手順とスクリプトのモデルの指定を、版を書かずに Opus・Sonnet の最新版を指す形にし、古い版を使えと読まれないようにする。

範囲外: ADR の中のモデルの版(決めたときの記録なので直さない)。Claude でない会社のモデル(0198-multi-vendor-models)。

## 要件

### R1 モデルは版を書かずに、Opus・Sonnet の最新版で指す

- 要件: task-team の手順とスクリプトのモデルの指定は、版を書かず、Opus・Sonnet の最新版を指す。
- 決定者: 利用者
- なぜ: 書いてある版は、決めたときの手持ちのモデルでコスパが最適だったものにすぎず、古い版を使う必要は無いから。版を書いたために、新しい版で動く PL が、古い版でチームを開始すると読んだ(2026-12-22、parlo の PL)。
- 受け入れ条件 R1-1: skill `task-team-lead` の、PL 自身のモデルを確かめる行と、SE・QA・PG のモデルの行に、モデルの版が無く、Opus・Sonnet の最新版を指している。
- 受け入れ条件 R1-2: 規則の1行を読ませるスクリプトは、`--model` を指定しなければ、最新の Opus で起動する。
- 受け入れ条件 R1-3: `claude/` の下の配るファイルに、モデルの版(`claude-opus-5-5`・`Opus 5.5` の形)が無い。

### 分けたタスク

### 決まっていない問い

## 設計

### ADR

- 0206-1 役割のモデルは、版を書かずに Opus・Sonnet の最新版で指す(提案)。(R1)

### 置くファイルと名前・データ

- `claude/skills/task-team-lead/SKILL.md` の30行目と33行目を、次の文に替える(SE が書く)。(R1-1)
  - 30行目: `- 子セッションを開始する前に、`get_session` で PL 自身のモデルと effort を取得し、最新の Opus の high でなければ、利用者に1行で伝える。(ADR 0160-1・0206-1)`
  - 33行目: `- SE と QA は最新の Opus の high、PG は最新の Sonnet の high で開始し、SE が設計レビューをしないと通知したら、QA を最新の Sonnet の high に替え、利用者が頼まない限り、ほかには替えない。(ADR 0067-1・0170-2・0174-5・0206-1)`
- `claude/skills/prompt-structure/ask_rule_line_meaning_in_fresh_sessions.py` の15行目 `DEFAULT_MODEL = "claude-opus-5-5"` を `DEFAULT_MODEL = "opus"  # 最新の Opus のエイリアス(ADR 0206-1)` にする(PG)。(R1-2)
- `docs/specs/ask_rule_line_meaning_in_fresh_sessions.py.md` の12行目を `- モデルは、`--model` で指定しなければ `opus`(最新の Opus を指す `claude` のエイリアス)。(ADR 0206-1)` にする(SE が設計のコミットで直す)。(R1-2)
- `tests/test_ask_rule_line_meaning_in_fresh_sessions.py` の `test_モデルを指定しなければOpusで起動する`(141〜145行目)の期待値を `"opus"` にし、`test_指定したモデルで起動する`(147〜151行目)で渡す値と期待値を `"sonnet"` にする(PG)。(R1-2)
- 新しいテスト `tests/test_shared_files_have_no_model_version.py`(PG)。`claude/` の下のテキストのファイルは、`tests/test_shared_files_have_no_owner_only_text.py` の `shared_files()` を import して集める。モデルの版は、正規表現 `(?i)\b(opus|sonnet|haiku|fable)[ -]?\d` で探し、当たりが無いことを確かめる。冒頭の説明に `(ADR 0206-1)` を書く。(R1-3)

### 手順

1. 設計のコミットで、仕様の12行目を直す。(R1-2)
2. SE が `task-team-lead` の2行を書いてコミットする。(R1-1)
3. PG が、スクリプト・テストを直し、新しいテストを足す。(R1-2・R1-3)
4. 確かめ方: `python -m unittest tests/test_ask_rule_line_meaning_in_fresh_sessions.py tests/test_shared_files_have_no_model_version.py` が通り、新しいテストは、`task-team-lead` の2行を直す前のコミットで失敗する。(R1-1・R1-3)

設計の根拠: `claude --help` の `--model` の説明と、公式の説明(https://code.claude.com/docs/en/model-config)は、`opus`・`sonnet` を最新のモデルのエイリアスとしている。エイリアスが指す版は、入っている `claude` の版で変わる。2026-12-22 に動かすと、2.1.354 では `claude-opus-5-6`・`claude-sonnet-5-6`、2.1.325 では `claude-opus-5-5`・`claude-sonnet-5-5` だった。

### テスト一覧

| テスト名 | テストサイズ | 受け入れ条件 |
|---|---|---|
| test_モデルを指定しなければOpusで起動する(期待値を `opus` に) | small | R1-2 |
| test_指定したモデルで起動する(値を `sonnet` に) | small | R1-2 |
| test_配るファイルにモデルの版が無い | small | R1-1・R1-3 |

### サブタスクの前提

## 実装

- スクリプトの既定のモデルを `opus` にした(`ask_rule_line_meaning_in_fresh_sessions.py` の `DEFAULT_MODEL`)。(R1-2)
- 既存のテスト2つの値を `opus`・`sonnet` にした。(R1-2)
- 新しいテスト `tests/test_shared_files_have_no_model_version.py` を足した。`shared_files()` は、テストのフォルダを `sys.path` に足してから import する。(R1-3)
- 実行: `python -m unittest tests/test_ask_rule_line_meaning_in_fresh_sessions.py tests/test_shared_files_have_no_model_version.py` が通る(12件)。`python -m unittest discover -s tests` が通る(215件)。`python scripts/lint.py` が通る。medium は CI に任せた。
- 新しいテストは、SE が直す前(コミット 98d2445)の `task-team-lead` の `SKILL.md` に `opus-5`・`sonnet-5` が各2つあるので、そのコミットでは失敗する。直した後(コミット 66b600a)は通る。

## レビュー

- [x] Nit: 設計の `tests/test_ask_rule_line_meaning_in_fresh_sessions.py` の行が R1-3 を指すが、R1-3 は `claude/` の下のファイルの条件で、`tests/` の下のこのテストには当たらない(テスト一覧の行は R1-2 だけを指している)。
- [x] 新しいテストの `shared_files()` を、設計の「import して集める」と違い、`importlib.util.spec_from_file_location` でパスから読み込んでいる。tests/ の下のほかのファイルを使うテストは、`sys.path.insert(0, str(Path(__file__).resolve().parent))` の後に import している(`tests/medium_test_build_plugin.py` の12〜13行目など。`tests/helpers.py` の冒頭の説明も同じ)ので、`python -m unittest tests/<ファイル>.py` で動かしても読める。同じ形にする。
- [ ] Nit: 「設計の根拠」に足した事実のとおり、`opus` が指す版は入っている `claude` の版で変わる。このスクリプトが起動する、この PC の npm の `claude` は 2.1.325(npm の latest は 2.1.354)なので、マージしても `claude` を更新するまでは、既定のモデルは `claude-opus-5-5` になり、R1-2 の「最新の Opus で起動する」にならない。コードの直しは要らない。
