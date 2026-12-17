"""Keep the test running when the Claude API is not: network down, rate limit, overload, or credit used up.

ResilientDrafter wraps the Claude drafter. If an API call fails, THIS draft is written by the offline baseline
(the expert still reviews everything, and sees that it was a fallback). After 3 failures in a row the breaker
opens: for the next 2 minutes the API is not called at all, then one call tries again.
A bad model OUTPUT (e.g. invalid JSON) is not an outage: it is re-raised so the validator/retry path handles it.
"""

from __future__ import annotations

import threading
import time
from typing import Any

FAILS_TO_OPEN = 3
COOLDOWN_S = 120


def _api_error_kind(exc: BaseException) -> str | None:
    try:
        import anthropic
    except ImportError:  # pragma: no cover
        return None
    if isinstance(exc, anthropic.APITimeoutError):
        return "timeout"
    if isinstance(exc, anthropic.APIConnectionError):
        return "network"
    if isinstance(exc, anthropic.RateLimitError):
        return "rate limit"
    if isinstance(exc, anthropic.AuthenticationError):
        return "API key rejected"
    if isinstance(exc, anthropic.APIStatusError):
        msg = str(getattr(exc, "message", "") or exc).lower()
        if "credit" in msg or "billing" in msg or "balance" in msg:
            return "credit used up"
        if exc.status_code in (500, 502, 503, 529):
            return "API overloaded"
        return f"API error {exc.status_code}"
    return None


class ResilientDrafter:
    def __init__(self, primary: Any, fallback: Any, classify=_api_error_kind):
        self.primary, self.fallback, self.classify = primary, fallback, classify
        self._lock = threading.Lock()
        self.failures, self.open_until, self.down_since = 0, 0.0, None
        self.last_error: str | None = None
        self._local = threading.local()

    # the pipeline reads .name after drafting and resets/reads .calls for cost tracking (per thread)
    @property
    def name(self) -> str:
        return getattr(self._local, "used", self.primary.name)

    @property
    def calls(self) -> list:
        return self.primary.calls

    @calls.setter
    def calls(self, value: list) -> None:
        self.primary.calls = value

    def status(self) -> dict[str, Any]:
        now = time.time()
        return {"model_ok": self.down_since is None, "down_since": self.down_since, "reason": self.last_error,
                "retry_in_s": max(0, int(self.open_until - now)) if self.open_until > now else 0,
                "primary": self.primary.name}

    def draft(self, *args: Any, **kwargs: Any):
        if time.time() < self.open_until:
            return self._fallback(*args, **kwargs)
        try:
            out = self.primary.draft(*args, **kwargs)
        except Exception as exc:
            kind = self.classify(exc)
            if kind is None:
                raise            # bad output, not an outage: let the validator / retry path handle it
            with self._lock:
                self.failures += 1
                self.last_error = kind
                self.down_since = self.down_since or time.time()
                if self.failures >= FAILS_TO_OPEN:
                    self.open_until = time.time() + COOLDOWN_S
            return self._fallback(*args, **kwargs)
        with self._lock:
            self.failures, self.open_until, self.down_since, self.last_error = 0, 0.0, None, None
        self._local.used = self.primary.name
        return out

    def _fallback(self, *args: Any, **kwargs: Any):
        self._local.used = "baseline-fallback"
        return self.fallback.draft(*args, **kwargs)
