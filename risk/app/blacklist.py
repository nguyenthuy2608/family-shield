"""Task 15: warning list of recipient accounts / phone numbers, stored only as hashes of normalised identifiers.

No public bulk list exists (NCSC tinnhiemmang.vn is per-lookup, SIMO is not public); nothing is scraped. Entries come
from official announcements entered by hand (data/blacklist_add.py) or are demo entries (source: demo).
Hash = HMAC-SHA256(PII_SALT, normalised identifier), base64url without padding (spec §10: api -> risk sends keyed
hashes; plain SHA-256 of a phone number is brute-forceable). Without PII_SALT the public DEMO_SALT is used: it only
protects the fake demo identifiers committed in data/blacklist.yaml; production sets PII_SALT and builds its own list.
"""
import base64
import hashlib
import hmac
import os
import re
from datetime import date
from pathlib import Path

import yaml

BLACKLIST_PATH = Path(os.environ.get("BLACKLIST_PATH", Path(__file__).resolve().parent.parent / "data" / "blacklist.yaml"))
DEMO_SALT = "family-shield-demo-salt"  # public on purpose: demo identifiers only


def normalize(raw: str, kind: str) -> str:
    """account -> '<BANKCODE>:<digits>'; phone -> '+84<9 digits>'."""
    s = raw.strip()
    if kind == "phone":
        d = re.sub(r"\D", "", s)
        if d.startswith("84"):
            d = d[2:]
        return "+84" + d.lstrip("0")
    m = re.match(r"\s*([A-Za-z]+)\s*[:\s-]?\s*(.*)$", s)
    if not m:
        raise ValueError("account must start with a bank code")
    digits = re.sub(r"\D", "", m.group(2))
    return f"{m.group(1).upper()}:{digits}"


def hash_id(normalized: str) -> str:
    key = (os.environ.get("PII_SALT") or DEMO_SALT).encode()
    return base64.urlsafe_b64encode(hmac.new(key, normalized.encode(), hashlib.sha256).digest()).rstrip(b"=").decode()


def _load(path: Path) -> list[dict]:
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or []) if path.exists() else []


def add_entry(path: Path, identifier: str, kind: str, source: str, source_url: str, status: str) -> dict:
    """Hash and append (the raw identifier is never written)."""
    assert status in ("scam", "verifying") and kind in ("account", "phone")
    entry = {"hash": hash_id(normalize(identifier, kind)), "kind": kind, "source": source, "source_url": source_url,
             "listed_at": date.today().isoformat(), "status": status}
    rows = [r for r in _load(path) if r["hash"] != entry["hash"]] + [entry]
    path.write_text(yaml.safe_dump(rows, allow_unicode=True, sort_keys=False), encoding="utf-8")
    return entry


class BlacklistProvider:
    def check(self, hashes: list[str]) -> dict:
        raise NotImplementedError


class LocalListProvider(BlacklistProvider):
    def __init__(self, path: Path = BLACKLIST_PATH):
        self.index = {r["hash"]: r for r in _load(path)}

    def check(self, hashes: list[str]) -> dict:
        matches = [{k: self.index[h][k] for k in ("kind", "source", "source_url", "status", "listed_at")}
                   for h in hashes if h in self.index]
        return {"flagged": any(m["status"] == "scam" for m in matches),
                "under_review": any(m["status"] == "verifying" for m in matches), "matches": matches}


class OfficialApiProvider(BlacklistProvider):
    """Stub: integrate SIMO (NHNN – Bộ Công an) / NCSC lookups when MoMo deploys for real."""

    def check(self, hashes: list[str]) -> dict:
        raise NotImplementedError("official provider not available in the demo")
