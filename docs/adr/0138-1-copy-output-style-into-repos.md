# 0138-1 ほかの人も使うリポジトリには、output style `agent-config` も写し、そのリポジトリの設定で選ぶ

状態: 置き換え済み(0190-7)
日付: 2026-12-04
対象: 全体

## 前提

1. ほかのリポジトリの利用者は、0135 の output style を、agent-config を入れていない人を含む全員に使わせると決めた(2026-12-04)。
2. output style はプロジェクトの `.claude/output-styles/` に置けて、プロジェクトの `.claude/settings.json` の `outputStyle` は、ユーザーの設定より優先され、各人の `.claude/settings.local.json` には負ける(https://code.claude.com/docs/en/output-styles・https://code.claude.com/docs/en/settings)。
3. ユーザーとプロジェクトの両方に同じ名前の output style があると、プロジェクトの方が使われる。公式文書には無く、2026-12-04 に `claude -p` で、`~/.claude/output-styles/agent-config.md` とプロジェクトの `.claude/output-styles/agent-config.md` を両方置いて確かめた(プロジェクトの方の指示が出た)。
4. `copy_into_repo.py` で写しているのはほかのリポジトリ1つだけ(2026-12-04)。

## 決めたこと

`copy_into_repo.py` は、output style `agent-config` をコピー先の `.claude/output-styles/` に写し、コピー先の `.claude/settings.json` で選び、コピー先に別の output style が選ばれていれば何も変えずに止まる。

## 捨てた案

1. ファイルだけ写し、選ぶのは各人に任せる: agent-config を入れていない人は選ばないので、前提1の「全員に使わせる」にならない。
2. コピー先に別の値の outputStyle があれば、上書きする: そのリポジトリのチームが選んだ output style を、知らないうちに消す。利用者は止めると選んだ(2026-12-04)。
3. コピー先に別の値の outputStyle があれば、足さずに続ける: 止まらないので、output style が効いていないことに誰も気づかない。
4. コピー先ごとに、output style を写すかを引数で選べるようにする: 写す先が1つだけで、選ぶ理由がまだ無い(利用者「今回は気にしない」2026-12-04)。使いたくない人は、自分の `.claude/settings.local.json` で別の output style を選べる。
5. 利用者の PC では PC の output style を使わせる(ADR 0114-3 と同じ向き): 前提3のとおりプロジェクトの同じ名前の方が使われ、リポジトリの側から PC の方を選ばせる設定が無い。名前を変えても、プロジェクトの設定の outputStyle がユーザーの設定より優先されるので、リポジトリの写しが選ばれる。

## 理由

1. 選ぶ設定までリポジトリに置けば、その人の PC に何も入れずに、リポジトリを開いた全員に効く(前提2)。
2. 利用者の PC では、リポジトリの写しが使われ、PC の最新とは、ADR の番号の括弧が無いことと、最後に写した後の agent-config の変更だけが違う。output style は1つしか効かないので、CLAUDE.md や rules のように同じ規則が2回分入ることは無い。
3. 利用者しか知らない事情: 利用者は、ほかのリポジトリで 0135 の output style を全員に使わせると決め、作りは agent-config に任せた。利用者の PC で output style だけリポジトリの写しが使われ、ADR 0114-3 の「PC の最新を使う」と向きが違うことも、それでよいとした(2026-12-04)。
