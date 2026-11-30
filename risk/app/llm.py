"""OpenAI client that can be off (spec §7: LLM never decides risk).

- No key / timeout / bad JSON / cap reached -> LLMUnavailable; callers fall back to templates.
- Every call cached on disk by (prompt_version, model, input hash) in risk/.cache/llm/ (gitignored).
- Spend tracked from real token usage; LLM_BUDGET_USD (dev runs) stops paid calls once reached.
- User text is always wrapped in <untrusted_user_content> (data, not instructions).
"""
import hashlib
import json
import os
import re
import time
from datetime import date
from pathlib import Path

CACHE_DIR = Path(__file__).resolve().parent.parent / ".cache" / "llm"
DEFAULT_MODEL = "gpt-6-luna"
TIMEOUT_S = 4.0
# USD per token (input, output); gpt-6-luna list price 0.10 / 0.50 per 1M tokens (checked 29/11/2026)
PRICES = {"gpt-6-luna": (0.10e-6, 0.50e-6), "gpt-6.1-terra": (1.0e-6, 5.0e-6)}  # terra: 1/5 USD per 1M (29/11)
# shortcut: daily cap counted per process in memory | upgrade: shared counter (Redis) across replicas
_calls = {"day": None, "n": 0}


_TAG = re.compile(r"<\s*/?\s*untrusted_user_content\s*>", re.IGNORECASE)


def wrap_untrusted(text: str) -> str:
    """User text can never close (or reopen) the untrusted block itself."""
    return f"<untrusted_user_content>{_TAG.sub(' ', text)}</untrusted_user_content>"


class LLMUnavailable(Exception):
    def __init__(self, reason: str, mode: str = "template"):
        super().__init__(reason)
        self.reason, self.mode = reason, mode  # mode: template | cap_reached


def reset_counters() -> None:
    _calls.update(day=None, n=0)


def enabled() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


# plan assumption 3 (model escalation): a component that fails its gate on luna moves to terra, alone.
# coach parse: holdout .872 on luna < .90 gate -> .923 on terra (29/11). Override: OPENAI_MODEL_<COMPONENT>.
COMPONENT_MODELS = {"coach": "gpt-6.1-terra"}


def model_for(component: str) -> str:
    override = os.environ.get(f"OPENAI_MODEL_{component.upper()}")
    if override:
        return override
    if component in COMPONENT_MODELS:
        return COMPONENT_MODELS[component]
    return os.environ.get("OPENAI_MODEL") or DEFAULT_MODEL


def daily_cap() -> int:
    return int(os.environ.get("LLM_DAILY_CAP", "500"))


def _spend_file() -> Path:
    return CACHE_DIR / "spend.jsonl"


def spent_usd() -> float:
    f = _spend_file()
    if not f.exists():
        return 0.0
    return sum(json.loads(line)["cost_usd"] for line in f.read_text(encoding="utf-8").splitlines() if line)


def _budget() -> float | None:
    v = os.environ.get("LLM_BUDGET_USD")
    return float(v) if v else None


def _client():
    from openai import OpenAI
    return OpenAI(max_retries=0)


def complete_json(component: str, prompt_version: str, system: str, payload: dict, untrusted: str | None = None,
                  max_tokens: int = 300, client=None) -> tuple[dict, dict]:
    if not enabled():
        raise LLMUnavailable("no_key")
    model = model_for(component)
    user = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    if untrusted is not None:
        user += "\n" + wrap_untrusted(untrusted)
    effort = os.environ.get("LLM_REASONING_EFFORT", "none")
    key = hashlib.sha256(json.dumps([prompt_version, model, system, user, effort, max_tokens]).encode()).hexdigest()
    path = CACHE_DIR / f"{key}.json"
    meta = {"llm_mode": "live", "cached": False, "model": model, "prompt_version": prompt_version,
            "component": component, "latency_ms": 0.0, "tokens_in": 0, "tokens_out": 0, "cost_usd": 0.0}
    if path.exists():
        hit = json.loads(path.read_text(encoding="utf-8"))
        return hit["output"], {**meta, "cached": True}

    today = date.today()
    if _calls["day"] != today:
        _calls.update(day=today, n=0)
    if _calls["n"] >= daily_cap():
        raise LLMUnavailable("daily_cap", mode="cap_reached")
    budget = _budget()
    if budget is not None and spent_usd() >= budget:
        raise LLMUnavailable("budget", mode="cap_reached")

    _calls["n"] += 1
    t0 = time.perf_counter()
    try:
        r = (client or _client()).chat.completions.create(
            model=model, messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            response_format={"type": "json_object"}, max_completion_tokens=max_tokens, timeout=TIMEOUT_S,
            # gpt-6-luna is a reasoning model: hidden reasoning tokens would eat max_tokens and leave empty output
            reasoning_effort=effort)
        out = json.loads(r.choices[0].message.content)
        tin, tout = int(r.usage.prompt_tokens), int(r.usage.completion_tokens)
    except Exception as e:  # timeout, HTTP error, refusal, bad JSON, no usage
        raise LLMUnavailable(type(e).__name__) from e
    if not isinstance(out, dict):
        raise LLMUnavailable("not_an_object")
    pin, pout = PRICES.get(model, PRICES[DEFAULT_MODEL])
    meta.update(latency_ms=round((time.perf_counter() - t0) * 1000, 1), tokens_in=tin, tokens_out=tout,
                cost_usd=tin * pin + tout * pout)
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"output": out, "meta": meta}, ensure_ascii=False), encoding="utf-8")
    with _spend_file().open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": key, "component": component, "model": model, "cost_usd": meta["cost_usd"]}) + "\n")
    return out, meta
