# show_context_usage.py

## 振る舞い

- 利用者の発言(UserPromptSubmit)のたびに、会話の記録(`transcript_path`)の最後の応答(API の失敗や中断の応答 `<synthetic>` を除く)の使用量(`input_tokens`・`cache_read_input_tokens`・`cache_creation_input_tokens` の和)を、「コンテキストの使用量: <万の単位で小数1桁>万トークン。(ADR 0187-3)」として Claude に伝える。(ADR 0187-3)
- 記録が無いか、使用量の入った応答が無いときは、何も伝えない。
