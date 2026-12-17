---
name: test-size
description: テストのファイルを作る・直す・名前を付けるときに読む、medium と large のテストの印の付け方。(ADR 0190-3)
---

## 目的: 遅いテストを待たずに、その時に要るテストだけを実行できる(ADR 0009-2)

- medium と large のテストには、テストフレームワークのタグで `medium`・`large` を付ける。
- タグの無いテストフレームワークでは、medium と large のテストのファイル名に、プレフィックス `medium_`・`large_` を付ける。(ADR 0073-1)
