# 0124-2 agent-config の main の保護ブランチで、GitHub Actions の成功を求めない

状態: 採用
日付: 2026-12-03
対象: 全体

## 決めたこと

agent-config の main に保護ブランチの必須のステータスチェックを設けず、マージの前に GitHub Actions の成功を待つのは、全体の CLAUDE.md の指針(CI のサーバーがあれば、マージの前に成功を待つ)に任せる。

## 捨てた案

1. 必須のステータスチェックを設け、管理者にも効かせる(「Do not allow bypassing the above settings」): 成功を GitHub が守る。ただし理由 1 のとおり。
2. 必須のステータスチェックを設け、管理者には効かせない(既定): 利用者は管理者で、PL は利用者の権限で push するので、何も守られない。

## 理由

1. 利用者(2026-12-03): 守らせて管理者にも効かせると、PL の、手元でマージして push する手順が通らなくなるかもしれず、PL のマージの手順を変えることになる。守らせなければ、その手順を変えずに済む。必須のステータスチェックは、成功したコミットを main に入れるよう求め、既定では管理者に効かない(https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-protected-branches/about-protected-branches)。PL が手元で作るマージコミットは、push の前に GitHub Actions を通らない。
2. 見直すのは、PL のマージを PR か、テスト済みのコミットへの早送りに変えるとき。
