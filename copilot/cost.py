"""Token usage -> dollars. Prices are USD per million tokens from the public Anthropic price list
(checked 2026-12): input, output, cache read, cache write (5-minute cache = 1.25 x input).
Unknown models cost None instead of a guess, so a wrong number never reaches a report."""

from __future__ import annotations

from typing import Any

PRICES = {
    "claude-sonnet-5-5": (2.00, 10.00, 0.10, 2.50),
    "claude-haiku-5-5": (0.10, 0.50, 0.01, 0.125),
}


def usage_of(resp: Any, model: str) -> dict[str, Any]:
    u = getattr(resp, "usage", None)
    get = (lambda k: int(getattr(u, k, 0) or 0)) if u is not None else (lambda k: 0)
    return {"model": model, "input": get("input_tokens"), "output": get("output_tokens"),
            "cache_read": get("cache_read_input_tokens"), "cache_write": get("cache_creation_input_tokens")}


def cost_usd(u: dict[str, Any]) -> float | None:
    p = PRICES.get(u.get("model", ""))
    if p is None:
        return None
    return (u["input"] * p[0] + u["output"] * p[1] + u["cache_read"] * p[2] + u["cache_write"] * p[3]) / 1_000_000


def total(calls: list[dict[str, Any]]) -> dict[str, Any]:
    """Sum of several API calls (draft + retry, or translation attempts)."""
    out = {"calls": len(calls), "input": 0, "output": 0, "cache_read": 0, "cache_write": 0, "cost_usd": 0.0,
           "models": sorted({c["model"] for c in calls})}
    for c in calls:
        for k in ("input", "output", "cache_read", "cache_write"):
            out[k] += c[k]
        cu = cost_usd(c)
        if cu is None:
            out["cost_usd"] = None
        elif out["cost_usd"] is not None:
            out["cost_usd"] += cu
    if out["cost_usd"] is not None:
        out["cost_usd"] = round(out["cost_usd"], 6)
    return out
