# remind_pin_after_starting_se.py

## 振る舞い

- `start_session` で、`name` が `-se` で終わるセッションを開始した直後に、「開始した SE を、`set_pinned` でピン留めする。(ADR 0057-2)」を Claude に通知する。(ADR 0057-2)
- `name` が `-se` で終わらないセッションと、`name` の無い `start_session` の後には、何も通知しない。
