"""Read-only agent tools (addendum-all §C6). Every tool reads only the signed ctx or reviewed knowledge files,
and returns {id, data} so answers can cite the id."""
import re
from functools import lru_cache
from pathlib import Path

import yaml

from app.agents.perception import normalize
from app.pii import round_amount, scrub_value
from app.scenarios import by_code, load_scenarios

DATA = Path(__file__).resolve().parent.parent.parent / "data"
GENERIC_SCRIPT = ["Có ai đang gọi điện hoặc nhắn tin bảo chuyển khoản này không?",
                  "Người nhận là ai, mình đã gặp hoặc gọi trực tiếp cho họ chưa?",
                  "Có ai dặn không được kể với người nhà không?"]
ALERT_FIELDS = ["level", "score", "reason_codes", "likely_scenario", "amount", "recipient_masked", "recipient_summary",
                "relation", "status", "hold_until", "counterfactuals", "blacklist_source"]


SCRUBBED_FIELDS = ("recipient_masked", "recipient_summary", "relation")  # free text from api/ -> pii_scrub


def get_alert(ctx: dict) -> dict:
    d = ctx["data"]
    out = {k: d[k] for k in ALERT_FIELDS if d.get(k) is not None}
    for k in SCRUBBED_FIELDS:
        if k in out:
            out[k] = scrub_value(out[k])
    if "amount" in out:
        out["amount"] = round_amount(out["amount"])
    return {"id": "alert", "data": out}


def _case_scenario(ctx: dict) -> str | None:
    ls = ctx["data"].get("likely_scenario") or {}
    code = ls.get("code") if ls.get("match") in ("high", "medium") else None
    return code if code in {s.code for s in load_scenarios()} else None  # unknown code from api/ -> generic


def get_scenario_guide(ctx: dict, code: str) -> dict | None:
    """Only the case's own scenario (validator also blocks other scenarios in answers)."""
    if not code or code != _case_scenario(ctx):
        return None
    s = by_code(code)
    return {"id": f"scenario:{code}", "data": {"code": code, "name": s.name, "signs": s.guide.signs,
                                                "advice": s.guide.advice, "sources": s.sources}}


def get_call_script(ctx: dict) -> dict:
    code = _case_scenario(ctx)
    qs = by_code(code).guide.call_script if code else GENERIC_SCRIPT
    return {"id": "call_script", "data": {"scenario": code, "questions": list(qs)[:3]}}


@lru_cache(maxsize=1)
def faq() -> list[dict]:
    return yaml.safe_load((DATA / "faq.yaml").read_text(encoding="utf-8"))


# shortcut: keyword overlap, not BM25 | upgrade: BM25 over faq + aftercare knowledge
def search_faq(ctx: dict, query: str, k: int = 3) -> list[dict]:
    """Keyword overlap on faq.yaml (no vector DB); <= 3 items with ids to cite."""
    q = set(normalize(query).split())
    scored = []
    for item in faq():
        words = set(" ".join(item["keywords"]).split()) | set(normalize(item["q"]).split())
        hits = sum(1 for kw in item["keywords"] if set(kw.split()) <= q) * 3 + len(q & words)
        if hits:
            scored.append((hits, item))
    scored.sort(key=lambda x: -x[0])
    return [{"id": f"faq:{it['id']}", "data": {"q": it["q"], "a": it["a"], "source": it["source"]}}
            for _, it in scored[:k]]


def knowledge_version() -> str:
    import hashlib
    h = hashlib.sha256()
    for f in sorted(DATA.glob("*.yaml")):
        h.update(f.read_bytes())
    return h.hexdigest()[:12]


def digits_in(text: str) -> list[str]:
    return re.findall(r"\d+", text)
