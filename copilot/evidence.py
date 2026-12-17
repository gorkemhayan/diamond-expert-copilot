"""Evidence map: which policy fact backs each sentence of a reply.

Every sentence is classified as
  supported    it makes a claim and a policy fact contains its numbers/dates and most of its key words
               (first the facts the draft cites; then any valid fact in the knowledge base, marked "uncited",
               because an expert who edits the draft adds facts the copilot didn't pick)
  customer     it repeats what the customer said ("I've noted size 16 or 17"): nothing to back
  unsupported  it makes a claim (a number, a date, or policy words like "refund", "free", "warranty")
               but no fact backs it
  no_claim     greetings, questions back, refusals and process lines ("I can't promise a date",
               "If you share your order number...")

The expert sees this next to the draft. A reply with an unsupported claim needs a second, deliberate press to send.
Deterministic on purpose: no model judges the model.
Pilot test (2026-12-17) false alarms this version fixes: numbers the customer gave ("size 16 or 17",
"January 15th"), facts the expert added while editing, "Could you tell me which size system?", "I can't
promise a discount".
"""

from __future__ import annotations

import re
from typing import Any

from .retrieve import tokenize
from .validator import _month_days, _numbers

CLAIM_WORDS = re.compile(
    r"\b(return|refund|exchange|resiz\w*|warrant\w*|ship\w*|deliver\w*|free|cost|price|fee|charge\w*|insur\w*|financ\w*|"
    r"apr|affirm|paypal|discount|coupon|guarantee|cancel\w*|custom|international|customs|dut(y|ies)|tax\w*|days?|weeks?|"
    r"months?|hours?|overnight|saturday|certificate|lab|natural|carat|clean\w*|maintenance|eligible|within|until|only|"
    r"not available|cannot|can't|non-refundable|arriv\w*|in time|christmas|new year|holiday\w*|tomorrow|today)\b", re.I)
SOFT = re.compile(r"^(thanks|thank you|hi|hello|great question|good question|happy to help|of course|congratulations|"
                  r"i'm (so |very )?sorry|i understand)\b", re.I)
# What the assistant says about itself or the next step, not about the policy
PROCESS = re.compile(
    r"\b(i|we) (can't|cannot|am not able to|'m not able to|won't be able to) (promise|confirm|guarantee|check|quote|see|offer)"
    r"|\bwill (follow up|take (it|this) (over|from here)|get back to you|review)"
    r"|^if you (share|send|tell|let)|\blet me know\b|\bfeel free\b|\bi can help\b|\bi('d| would) (be happy|love) to\b", re.I)


def sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])", (text or "").strip())
    return [p.strip() for p in parts if p.strip()]


ABSOLUTE = re.compile(r"\b(forever|always|never|unlimited|guaranteed?|any ?time|permanent(ly)?|instantly|immediately|"
                      r"no matter|whatever|double|triple)\b", re.I)


def _toks(text: str) -> set[str]:
    return {t for t in tokenize(text) if not t.replace(".", "").replace(",", "").replace("$", "").isdigit()}


def _coverage(sent: str, texts: list[str], vocab: set[str]) -> float:
    """Share of the sentence's policy words (words that occur anywhere in the knowledge base) found in these facts.
    Filler like "make sure", "safest way" doesn't count either way."""
    key = _toks(sent) & vocab
    if not key:
        return 0.0
    ft = set().union(*[_toks(t) for t in texts])
    return len(key & ft) / len(key)


def _pairs(facts: list[Any] | None) -> list[tuple[str, str]]:
    return [(f["id"], f["text"]) if isinstance(f, dict) else (f.id, f.text) for f in facts or []]


def _percents(text: str) -> set[str]:
    return set(re.findall(r"(\d+(?:\.\d+)?)\s?(?:%|percent)", text, re.I))


def _absolutes(sent: str) -> list[str]:
    return [m.group(0) for m in ABSOLUTE.finditer(sent)]


def _search(sent, nums, dates, cited, uncited, vocab):
    """Best backing: cited facts alone or in pairs (bar 0.5); a fact the copilot didn't cite needs 0.8 alone,
    or 0.7 together with a cited one. Two uncited facts never combine: that made "your ring will arrive before
    Christmas" look 100% backed in testing."""
    absol = _absolutes(sent)
    cands = []
    for group, bar, unc in ([[c] for c in cited] + [[a, b] for i, a in enumerate(cited) for b in cited[i + 1:]], 0.5, False), \
                           ([[u] for u in uncited], 0.8, True), \
                           ([[c, u] for c in cited for u in uncited], 0.7, True):
        for g in group:
            texts = [t for _, t in g]
            joined = " ".join(texts).lower()
            if nums - _numbers(" ".join(texts)) or dates - _month_days(" ".join(texts)):
                continue
            if any(a.lower() not in joined for a in absol):
                continue
            if _percents(sent) - _percents(joined):
                continue                 # "10% off" is not backed by "10-15 business days"
            sc = _coverage(sent, texts, vocab)
            if sc >= bar:
                # prefer: higher coverage, then a single fact over a pair, then cited over uncited
                cands.append((round(sc, 3), -len(g), not unc, sc, "+".join(i for i, _ in g), unc))
    if not cands:
        return None, 0.0, False
    *_, sc, fid, unc = max(cands)
    return fid, sc, unc


def evidence_map(reply: str, facts: list[Any], all_facts: list[Any] | None = None,
                 customer_text: str = "") -> list[dict[str, Any]]:
    """facts: the facts the draft cites (objects with .id/.text or dicts). all_facts: every valid fact, tried second.
    customer_text: the customer's own messages; numbers and dates found there need no policy source."""
    cited = _pairs(facts)
    cited_ids = {c[0] for c in cited}
    uncited = [p for p in _pairs(all_facts) if p[0] not in cited_ids]
    vocab = set().union(*[_toks(t) for _, t in cited + uncited]) if cited or uncited else set()
    said_nums, said_dates = _numbers(customer_text), _month_days(customer_text)
    out = []
    reply = re.sub(r"\[EXPERT:[^\]]*\]", " ", reply or "", flags=re.I)   # the note for the expert is not a claim
    for sent in sentences(reply):
        nums = _numbers(sent) - said_nums
        dates = _month_days(sent) - said_dates
        own = _numbers(sent) | _month_days(sent)
        question = sent.rstrip().endswith("?")
        process = bool(PROCESS.search(sent)) and not nums and not dates and not _absolutes(sent)
        is_claim = bool(nums or dates or CLAIM_WORDS.search(sent) or _absolutes(sent))
        if question or process or not is_claim or (SOFT.match(sent) and not nums and not dates and not CLAIM_WORDS.search(sent)):
            out.append({"sentence": sent, "status": "no_claim", "fact": None, "score": 0.0})
            continue
        fid, score, unc = _search(sent, nums, dates, cited, uncited, vocab)
        if fid:
            out.append({"sentence": sent, "status": "supported", "fact": fid, "score": round(score, 2), "uncited": unc})
        elif customer_text and own and not nums and not dates and len(_toks(sent) & _toks(customer_text)) >= 2:
            out.append({"sentence": sent, "status": "customer", "fact": None, "score": 0.0})
        else:
            out.append({"sentence": sent, "status": "unsupported", "fact": None, "score": round(score, 2)})
    return out


def summary(items: list[dict[str, Any]]) -> dict[str, int]:
    return {k: sum(1 for i in items if i["status"] == k) for k in ("supported", "unsupported", "no_claim", "customer")}
