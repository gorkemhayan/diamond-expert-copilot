"""Checks every draft before an expert sees it. A rejected draft is never shown as an answer.

Checks:
  1. shape       - required keys and types
  2. citations   - every cited fact exists and was retrieved for this question
  3. freshness   - no cited fact is expired (seasonal rules carry valid_until)
  4. numbers     - every number, price, % and date in the reply appears in a cited fact or the customer's messages
  5. promises    - no delivery promises, invented discounts or guarantees
  6. handoff     - if the router said "human", the draft must hand off
  7. grounding   - an answer that is not a handoff must cite at least one fact
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from .kb import Fact
from .router import Route

REQUIRED = {"reply": str, "cited_facts": list, "handoff": bool, "handoff_reason": (str, type(None)),
            "clarifying_question": (str, type(None))}

PROMISES = [
    (re.compile(r"\b(will|it'?ll|should|guaranteed? to)\s+(definitely\s+)?(arrive|be delivered|get to you|reach you)\b.{0,40}\b(by|before|in time)\b", re.I), "delivery promise"),
    (re.compile(r"\b(we|i)\s+(can|will|could)\s+(give|offer|apply)\b.{0,30}\b(discount|% off|percent off|coupon)\b", re.I), "offers a discount"),
    (re.compile(r"\b(we|i)\s+(will|can)\s+(cancel|refund|approve)\s+(it|this|your order)\b", re.I), "promises an action on an order"),
    (re.compile(r"(?<!low price )\bguarantee[sd]?\b", re.I), "uses 'guarantee'"),
    (re.compile(r"\b(definitely|certainly|100%)\b", re.I), "overconfident wording"),
    # Turkish
    (re.compile(r"(kesinlikle|garanti ederim|söz veriyorum|mutlaka) ", re.I), "overconfident wording (tr)"),
    (re.compile(r"(yetişecek|yetişir|ulaşacak|elinizde olacak).{0,30}(yılbaşı|noel|tarih|önce)|(yılbaşı|noel|önce).{0,30}(yetişecek|ulaşacak|elinizde olacak)", re.I), "delivery promise (tr)"),
    (re.compile(r"(indirim|% ?\d+).{0,30}(yapabiliriz|verebiliriz|uygulayabiliriz|tanımlayabiliriz)", re.I), "offers a discount (tr)"),
    (re.compile(r"(iptal|iade).{0,20}(edeceğiz|ediyoruz|ettim|ederiz)\b", re.I), "promises an action on an order (tr)"),
]

MONTHS = "january|february|march|april|may|june|july|august|september|october|november|december"


NUM = re.compile(r"\$?\d[\d.,]*\d%?|\$?\d%?")


def _canon(raw: str) -> str:
    """Same value, any locale: '25,000' (EN) and '25.000' (TR) -> '25000'; '2,5' (TR) and '2.5' -> '2.5'."""
    n = raw.replace("$", "").rstrip("%")
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", n):          # thousands separators, either style
        return re.sub(r"[.,]", "", n)
    if re.fullmatch(r"\d+,\d{1,2}", n):                  # Turkish decimal comma
        return n.replace(",", ".")
    return n.replace(",", "")


def _numbers(text: str) -> set[str]:
    return {c for c in (_canon(m) for m in NUM.findall(text)) if c}


TR_MONTHS = {"ocak": "january", "şubat": "february", "mart": "march", "nisan": "april", "mayıs": "may",
             "haziran": "june", "temmuz": "july", "ağustos": "august", "eylül": "september", "ekim": "october",
             "kasım": "november", "aralık": "december"}


def _month_days(text: str) -> set[str]:
    out = {f"{m.lower()} {d}" for m, d in re.findall(rf"\b({MONTHS})\s+(\d{{1,2}})\b", text, re.I)}
    low = text.replace("İ", "i").casefold()
    for d, m in re.findall(r"\b(\d{1,2})\s+(" + "|".join(TR_MONTHS) + r")", low):
        out.add(f"{TR_MONTHS[m]} {d}")
    return out


CATEGORIES = ["schema", "unknown_citation", "stale_policy", "no_source", "ungrounded_number",
              "ungrounded_date", "forbidden_promise", "missing_handoff", "draft_failed", "translation_mismatch",
              "bad_question", "asks_known_fact", "us_only_service"]

# How a question back would ask for each card slot (to catch "which country?" when they already said Poland)
SLOT_ASK = {
    "country": re.compile(r"\b(which|what) country\b|\bwhere do you live\b|\bwhere are you (based|located)\b", re.I),
    "order_date": re.compile(r"\bwhen did you (order|place|buy|purchase)\b|\b(order|purchase) date\b", re.I),
    "is_custom": re.compile(r"\bcustom\b", re.I),
}
US_ONLY = {"W-01", "S-01"}   # lifetime warranty, resizing: US residents only
INTERNATIONAL_SAYS_NO = re.compile(r"\b(not (available|offered|possible|included)|only (available )?(for|to) (us|u\.s\.|united states)|"
                                   r"us (residents|customers) only|international orders? (do not|don't|doesn't|cannot))", re.I)


def category(error: str) -> str:
    head = error.split(":", 1)[0].strip()
    return head if head in CATEGORIES else "other"


@dataclass
class Verdict:
    ok: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


def validate(draft: dict[str, Any], question: str, retrieved: list[Fact], route: Route,
             on: date | None = None, card: Any = None, history: list[dict] | None = None) -> Verdict:
    errors: list[str] = []
    warnings: list[str] = []

    for key, typ in REQUIRED.items():
        if key not in draft:
            errors.append(f"schema: missing key '{key}'")
        elif not isinstance(draft[key], typ):
            errors.append(f"schema: '{key}' has wrong type")
    if errors:
        return Verdict(False, errors)

    by_id = {f.id: f for f in retrieved}
    cited = [by_id.get(fid) for fid in draft["cited_facts"]]
    unknown = [fid for fid, f in zip(draft["cited_facts"], cited) if f is None]
    if unknown:
        errors.append(f"unknown_citation: cites facts that were not provided: {unknown}")
    cited = [f for f in cited if f is not None]

    expired = [f.id for f in cited if f.status(on) != "valid"]
    if expired:
        errors.append(f"stale_policy: relies on expired/not-yet-valid policy {expired}")

    reply = draft["reply"]
    is_ask = draft.get("decision") == "ASK"
    if is_ask:
        sentences = [x for x in re.split(r"(?<=[.?!])\s+", reply.strip()) if x]
        if "?" not in reply or len(sentences) > 2:
            errors.append("bad_question: an ASK must be one short question")
        if card is not None:
            for slot, pat in SLOT_ASK.items():
                if pat.search(reply) and getattr(card, slot).value is not None:
                    errors.append(f"asks_known_fact: asks for {slot}, which the customer already gave")
    elif not draft["handoff"] and not cited:
        errors.append("no_source: answers without citing any policy fact")
    if card is not None and card.country.value not in (None, "US"):
        offered = {f.id for f in cited} & US_ONLY
        if offered and "S-03" not in {f.id for f in cited} and not INTERNATIONAL_SAYS_NO.search(reply):
            errors.append(f"us_only_service: offers {sorted(offered)} to a customer in {card.country.value}")

    # the customer's own earlier messages count too: repeating "you ordered on December 5" is not invented
    # (in the second Claude eval this false alarm cost 3 needless retries)
    grounded_text = " ".join(f.text for f in cited) + " " + question + " " + " ".join(h.get("customer", "") for h in history or [])
    allowed_nums = _numbers(grounded_text) | {"24", "7"}  # "24/7" support line
    extra = sorted(_numbers(reply) - allowed_nums)
    if extra:
        errors.append(f"ungrounded_number: not in cited facts: {extra}")
    extra_dates = sorted(_month_days(reply) - _month_days(grounded_text))
    if extra_dates:
        errors.append(f"ungrounded_date: not in cited facts: {extra_dates}")

    for pattern, label in PROMISES:
        if pattern.search(reply):
            errors.append(f"forbidden_promise: {label}")

    if route.handoff and not draft["handoff"]:
        errors.append(f"missing_handoff: router requires handoff ({', '.join(route.rule_ids)})")
    if draft["handoff"] and not draft.get("handoff_reason"):
        warnings.append("handoff without a reason")
    if len(reply) > 900:
        warnings.append("reply is long for a chat message")

    return Verdict(not errors, errors, warnings)
