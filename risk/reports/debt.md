# Sổ nợ kỹ thuật (`risk/`)

Sinh bằng `python -m scripts.debt` từ các dấu `# shortcut:` trong code.

| Vị trí | Giới hạn hiện tại | Hướng nâng cấp |
|---|---|---|
| `app/agents/perception.py:114` | rules only; no LLM call when confidence is low | LLM JSON perception behind the cache when confidence < 0.6 |
| `app/agents/runtime.py:98` | summary = truncated older user turns | structured LLM summary with fact checks |
| `app/agents/tools.py:50` | keyword overlap, not BM25 | BM25 over faq + aftercare knowledge |
| `app/features.py:39` | unknown history imputed from the median with a Berka ratio | api/ always sends user_* from wallet history |
| `app/llm.py:20` | daily cap counted per process in memory | shared counter (Redis) across replicas |
| `data/generate.py:95` | receivers/pass-through sampled independently of senders | sample the AML joint (senders, receivers, pass-through) together |
| `scripts/debt.py:1` | <limit> | <path>` marker -> reports/debt.md (generated with git grep).""" |
| `scripts/debt.py:9` | ", "--", "*.py"], capture_output=True, text=True, |  |
| `scripts/debt.py:13` | ") if ":# shortcut:" in line else line.partition("# shortcut:") |  |
| `scripts/debt.py:17` | ` trong code.\n\n" \ |  |
| `train/train.py:26` | 25% of users carry a scam session (spec says ~1.5%) | real prevalence from MoMo labels; report precision at true prevalence |
