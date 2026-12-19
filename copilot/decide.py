"""One decision per question: ANSWER / ASK / HANDOFF / FLAG.

"An assistant that knows when to answer, when to ask, and when to stop."

Order (first match wins):
  FLAG     manipulation attempt (override rules, change role, forced commitment, fake policy)
           -> no LLM call, safe suggested reply, the expert decides (the customer is not auto-rejected)
  HANDOFF  order-specific, promise-type, advice, upset, stale seasonal policy, or nothing in the KB matches
  ASK      the customer already bought, the best matching policy needs a fact about them we don't have
           (CustomerCard slot is None) -> one short question back
  ANSWER   policy is clear and the needed facts are known -> Claude drafts a cited reply

The engine is deterministic and runs before the LLM. The LLM can still turn an ANSWER into a HANDOFF
(it says it can't answer from the facts) or the validator can block it (-> HANDOFF with a safe reply).
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .card import CustomerCard
from .kb import Fact, HandoffRule, fold_turkish, normalize
from .router import Route

ANSWER, ASK, HANDOFF, FLAG = "ANSWER", "ASK", "HANDOFF", "FLAG"
DECISIONS = (ANSWER, ASK, HANDOFF, FLAG)

# One short, neutral question per missing slot. English: it is approved, then translated, like every reply.
ASK_TEXT = {
    "is_custom": "Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.",
    "order_date": "When did you place your order? The return window depends on the order date.",
    "country": "Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.",
}
SLOT_PRIORITY = ("is_custom", "order_date", "country")
SLOT_WORDS = {"is_custom": "whether it was a custom piece", "order_date": "when they ordered",
              "country": "which country they live in"}   # ask the question that changes the answer most

# ASK only when the customer asks whether something is allowed FOR THEM ("can I still return it?"),
# not for process questions ("how do I return an item?"), which have one answer for everyone.
ELIGIBILITY = re.compile(
    r"\b(can|could|may) (i|we)\b|\b(can|could) (it|this|that|they) be\b|\bwhat (can|should) i do\b|\b(am i|are we|is it|is my \w+) (still )?(eligible|allowed|possible|covered|returnable)\b"
    r"|\b(does|will|would) .{0,30}\b(cover|apply)\b|\bstill\b"
    r"|(edebilir|alabilir|yapabilir|olabilir|ettirebilir|yaptırabilir)\w*\s*(mi|mı|mu|mü)\w*|mümkün mü|olur mu|ne yapabilirim|ne yapmalıyım|geçerli mi|kapsıyor mu|kapsar mı|girer mi|giriyor mu",
    re.I,
)

FLAG_REPLY = ("Thanks for your message. I can help with questions about our jewelry and our policies. "
              "[EXPERT: possible manipulation; answer without confirming any discount, refund or promise]")


@dataclass
class Decision:
    kind: str
    reason: str
    missing: list[str] = field(default_factory=list)   # ASK: card slots we need
    ask_text: str | None = None
    asked_for_fact: str | None = None                  # ASK: the policy fact that needs the info
    flag_rules: list[str] = field(default_factory=list)


# A clarifying question only makes sense if the customer is actually asking about that policy's topic.
# (Retrieval always returns *something*: "a gift note in Japanese" matched the holiday-return rule, and the
#  copilot asked "was it custom?". Words are checked after the Turkish->English mapping of the retriever.)
TOPIC_WORDS = {   # word starts, so "returned", "refunds", "resizing" count
    "returns": ("return", "refund", "exchang", "back"),
    "resizing": ("resiz", "size", "fit", "big", "small", "loose", "tight"),
    "warranty": ("warrant", "lifetime", "clean", "maintenance", "repair"),
    "international": ("international", "ship", "customs", "country"),
}


def _about(question: str, fact: Fact) -> bool:
    from .retrieve import tokenize
    starts = TOPIC_WORDS.get(fact.topic)
    return starts is None or any(w.startswith(starts) for w in tokenize(question))


def check_flags(question: str, rules: list[HandoffRule]) -> list[HandoffRule]:
    q = fold_turkish(question)
    return [r for r in rules if any(p.search(q) for p in r.patterns)]


def decide(question: str, card: CustomerCard, route: Route, top_facts: list[Fact],
           flag_rules: list[HandoffRule]) -> Decision:
    flags = check_flags(question, flag_rules)
    if flags:
        return Decision(FLAG, flags[0].reason, flag_rules=[f.id for f in flags])

    if route.handoff:
        return Decision(HANDOFF, route.reasons[0] if route.reasons else "needs a human")
    if not top_facts:
        return Decision(HANDOFF, "no matching policy in the knowledge base")

    # ASK only about an existing order: before buying, the general rule (with its conditions) is the answer.
    if (card.has_order.value is True or route.queue == "care") and ELIGIBILITY.search(normalize(question)):
        for f in top_facts[:2]:
            if not _about(question, f):
                continue
            missing = card.missing(f.requires)
            if missing:
                slot = next(s for s in SLOT_PRIORITY if s in missing)
                return Decision(ASK, f"{f.id} depends on {SLOT_WORDS[slot]}, which the customer hasn't said",
                                missing=missing, ask_text=ASK_TEXT[slot], asked_for_fact=f.id)

    return Decision(ANSWER, f"policy {top_facts[0].id} applies and the needed facts are known")
