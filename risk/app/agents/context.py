"""Signed agent context (addendum-all §C4): api/ authenticates, checks the protector's consent, filters the data,
then signs ctx with HMAC-SHA256(AGENT_CONTEXT_SECRET, canonical_json(ctx)). risk/ never reads a DB: tools only
read this signed ctx, so a prompt injection cannot reach anything outside it."""
import hashlib
import hmac
import json
import os
import time


class ContextError(Exception):
    """Bad / expired signature, wrong role or no secret configured -> HTTP 401."""


class ContextMalformed(ContextError):
    """Signature valid but the ctx shape is wrong (api/ bug) -> HTTP 422."""


MAX_TTL_S = 15 * 60 + 60  # contract: exp = now + 15 min; 60 s clock skew
NUMBER_FIELDS = ("amount", "minutes_since", "score")


def canonical_json(ctx: dict) -> str:
    return json.dumps(ctx, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _secret() -> bytes:
    s = os.environ.get("AGENT_CONTEXT_SECRET")
    if not s:
        raise ContextError("AGENT_CONTEXT_SECRET not configured")  # fail closed
    return s.encode()


def sign(ctx: dict) -> str:
    return hmac.new(_secret(), canonical_json(ctx).encode(), hashlib.sha256).hexdigest()


def _check_shape(ctx: dict) -> int:
    try:
        exp = int(ctx.get("exp", 0))
    except (TypeError, ValueError):
        raise ContextMalformed("exp must be unix time")
    d = ctx.get("data")
    if not isinstance(d, dict):
        raise ContextMalformed("data must be an object")
    for k in NUMBER_FIELDS:
        if d.get(k) is not None and (isinstance(d[k], bool) or not isinstance(d[k], (int, float))):
            raise ContextMalformed(f"data.{k} must be a number")
    for k in ("likely_scenario", "recipient_summary", "blacklist_source"):
        if d.get(k) is not None and not isinstance(d[k], dict):
            raise ContextMalformed(f"data.{k} must be an object")
    return exp


def verify(ctx: dict, sig: str, roles: tuple[str, ...] | None = None) -> dict:
    expected = sign(ctx)
    if not isinstance(sig, str) or not hmac.compare_digest(expected.encode(), sig.encode()):
        raise ContextError("bad signature")
    exp = _check_shape(ctx)
    now = time.time()
    if exp < now:
        raise ContextError("context expired")
    if exp - now > MAX_TTL_S:
        raise ContextError("context lifetime too long")
    if roles is not None and ctx.get("role") not in roles:
        raise ContextError("role not allowed")
    return ctx
