"""Decide before the LLM runs:
  1. may the copilot draft an answer, or must a human take over (handoff)?
  2. which live-chat queue does this belong to? (order: care rule > "already bought" words >
     "before buying" words > topic of the best matching facts)
     expert = Diamond & Jewelry Expert (before purchase: choosing, pricing, financing, shipping terms)
     care   = Care (existing order: returns, resizing, cancel, status, missing package, warranty)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .kb import Fact, HandoffRule, normalize

# Handoff rules that always mean "existing order"
CARE_RULES = {"HO-ORDER-SPECIFIC", "HO-MISSING-PACKAGE"}

# Handoff rules about choosing / verifying a product: Expert, unless the customer already owns it
EXPERT_RULES = {"HO-STONE-VERIFY", "HO-STYLE", "HO-PRICE-MATCH", "HO-DISCOUNT", "HO-ADVICE"}

# Fact topics -> queue, with a few per-fact exceptions
TOPIC_QUEUE = {
    "returns": "care", "resizing": "care", "orders": "care", "warranty": "care",
    "shipping": "expert", "international": "expert", "payment": "expert", "pricing": "expert",
    "custom": "expert", "product": "expert", "insurance": "expert", "contact": "expert",
}
FACT_QUEUE = {"I-03": "care", "S-03": "care", "W-03": "care",
              "H-05": "expert"}  # "will it arrive in time?" with no order yet = shipping times = Expert

# The customer talks about something they already bought / received
OWNED = re.compile(
    r"\b(i (ordered|bought|purchased|received|got)|my (order|package|purchase|delivery|shipment|cargo|ring|diamond|earrings|necklace)"
    r"|it (arrived|came)|order number|my money|i (returned|paid for))\b"
    r"|(aldım|aldığım|aldığımız|sipariş verdim|siparişim|siparişimi|kargom|kargomu|paketim|yüzüğüm|yüzüğümü|"
    r"elime geçti|teslim aldım|geldi ama|paramı|param geri|iade ettim|(büyük|küçük|bol|dar|buyuk|kucuk) geldi)",
    re.I,
)

# Hypothetical / not-yet-bought wording: a return or resize question asked BEFORE buying belongs to Expert
PRE_PURCHASE = re.compile(
    r"\b(if i (order|buy|purchase|get)|before (i|we) (buy|order)|(planning|thinking about|want|going) to (buy|order|get|propose)"
    r"|should i (buy|get|choose|pick)|if (she|he|they) (doesn't|does not|don't|do not) like)\b"
    r"|(alırsam|alacağım|almak istiyorum|almayı düşünüyorum|sipariş verirsem|sipariş versem|alsam|almalı mıyım|"
    r"beğenmezse|yaptırmak istiyorum|bir .{0,25} istiyorum|aldıktan sonra|alınca|alırsam|alacak olsam)",
    re.I,
)

QUEUE_NAMES = {"expert": "Diamond & Jewelry Expert", "care": "Care (existing orders)"}


@dataclass
class Route:
    handoff: bool
    rule_ids: list[str]
    reasons: list[str]
    priority: str  # normal | urgent
    queue: str = "expert"
    queue_reason: str = ""
    extra: dict = field(default_factory=dict)


def route(question: str, rules: list[HandoffRule]) -> Route:
    q = normalize(question)
    hits = [r for r in rules if any(p.search(q) for p in r.patterns)]
    return Route(
        handoff=bool(hits),
        rule_ids=[r.id for r in hits],
        reasons=[r.reason for r in hits],
        priority="urgent" if any(r.priority == "urgent" for r in hits) else "normal",
    )


# A definite reference to a thing the customer has ("can I return it?", "bunu değiştirebilir miyim").
DEFINITE = re.compile(
    r"\b(it|its|this (ring|one|piece|necklace|bracelet|item)|that one)\b|\bhow (do|can|should) i (return|send|exchange|resize|cancel)"
    r"|\b(onu|bunu|şunu|bunun|onun)\b"
    # Turkish marks a definite (already known) object with case endings: "yüzüğü küçültün", "yüzüğün ölçüsü"
    r"|\b(yüzüğ(ü|ün|e)|kolye(yi|nin)|bileziğ(i|in)|bileklik?(i|in)|küpe(yi|nin|leri)|alyans(ı|ın)|siparişi)\b", re.I)
AFTER_SALE_TOPICS = {"returns", "resizing", "warranty", "orders"}


def assign_queue(question: str, r: Route, top_facts: list[Fact], has_order: bool | None = None) -> None:
    """Set r.queue / r.queue_reason. Order: handoff rule > ownership words > what the customer said earlier >
    choosing/verifying rules > before-buying words > after-sale topic WITH a reference to an item > Expert.
    Pilot test: "what are the ring sizes?" and "for my wedding I need a ring" went to Care only because the best
    policy was about resizing. Without any sign that the customer already has something, it's a buying question."""
    care_rule = [i for i in r.rule_ids if i in CARE_RULES]
    if care_rule:
        r.queue, r.queue_reason = "care", f"rule {care_rule[0]}"
        return
    m = OWNED.search(normalize(question))
    if m:
        r.queue, r.queue_reason = "care", f"customer already bought: '{m.group(0)}'"
        return
    if has_order is True:
        r.queue, r.queue_reason = "care", "customer said earlier that they already bought"
        return
    expert_rule = [i for i in r.rule_ids if i in EXPERT_RULES]
    if expert_rule:
        r.queue, r.queue_reason = "expert", f"rule {expert_rule[0]}"
        return
    m = PRE_PURCHASE.search(normalize(question))
    if m:
        r.queue, r.queue_reason = "expert", f"asked before buying: '{m.group(0)}'"
        return
    definite = DEFINITE.search(normalize(question))
    for f in top_facts[:2]:
        qn = FACT_QUEUE.get(f.id) or TOPIC_QUEUE.get(f.topic)
        if qn == "care" and not definite and f.topic in AFTER_SALE_TOPICS:
            continue                  # an after-sale policy, but nothing says they have the item yet
        if qn:
            r.queue, r.queue_reason = qn, f"topic of {f.id} ({f.topic})" + (f", about '{definite.group(0)}'" if qn == "care" and definite else "")
            return
    r.queue, r.queue_reason = "expert", "no sign the customer already bought: a buying question"
