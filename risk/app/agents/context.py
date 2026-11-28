"""Signed agent context (addendum-all §C4): api/ authenticates, checks the protector's consent, filters the data,
then signs ctx with HMAC-SHA256(AGENT_CONTEXT_SECRET, canonical_json(ctx)). risk/ never reads a DB: tools only
read this signed ctx, so a prompt injection cannot reach anything outside it."""
import hashlib
import hmac
import json
import os
import time


class ContextError(Exception):
    """Bad / expired signature or no secret configured -> HTTP 401."""


def canonical_json(ctx: dict) -> str:
    return json.dumps(ctx, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _secret() -> bytes:
    s = os.environ.get("AGENT_CONTEXT_SECRET")
    if not s:
        raise ContextError("AGENT_CONTEXT_SECRET not configured")  # fail closed
    return s.encode()


def sign(ctx: dict) -> str:
    return hmac.new(_secret(), canonical_json(ctx).encode(), hashlib.sha256).hexdigest()


def verify(ctx: dict, sig: str) -> dict:
    expected = sign(ctx)
    if not hmac.compare_digest(expected, sig or ""):
        raise ContextError("bad signature")
    if int(ctx.get("exp", 0)) < time.time():
        raise ContextError("context expired")
    return ctx
