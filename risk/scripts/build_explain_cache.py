"""Task 9: pre-generate LLM explanations for every set of <= 3 reason codes x {user, guardian}.

set -a; . ../.env; set +a; LLM_BUDGET_USD=1.5 .venv/bin/python -m scripts.build_explain_cache
Only answers that pass explain.validate are stored; the rest fall back to templates at runtime.
"""
import itertools
import json
import os
from concurrent.futures import ThreadPoolExecutor

from app import explain, llm
from app.reasons import TRIGGERS


def main(workers: int = 8) -> None:
    os.environ.setdefault("LLM_DAILY_CAP", "3000")
    codes = list(TRIGGERS)
    combos = [list(c) for k in (1, 2, 3) for c in itertools.combinations(codes, k)]
    jobs = [(c, a) for c in combos for a in ("user", "guardian")]
    explain.CACHE = {}
    spent0 = llm.spent_usd()

    def one(job):
        c, a = job
        r = explain.explain(c, a)
        return explain.cache_key(c, a), r["message"] if r["source"] == "llm" else None

    with ThreadPoolExecutor(workers) as ex:
        out = dict(kv for kv in ex.map(one, jobs) if kv[1])
    explain.CACHE_PATH.write_text(json.dumps(dict(sorted(out.items())), ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"{len(out)}/{len(jobs)} cached, cost {llm.spent_usd() - spent0:.4f} USD")


if __name__ == "__main__":
    main()
