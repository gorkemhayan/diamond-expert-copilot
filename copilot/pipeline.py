"""question -> route -> retrieve -> draft -> validate (-> one retry) -> result for the expert."""

from __future__ import annotations

import os
import time
from dataclasses import asdict, dataclass, field
from typing import Any

from .cost import total
from .drafter import BaselineDrafter, ClaudeDrafter
from .evidence import evidence_map
from .resilience import ResilientDrafter
from .card import CustomerCard, extract_card
from .decide import ANSWER, ASK, FLAG, FLAG_REPLY, HANDOFF, Decision, decide
from .kb import Fact, load_facts, load_flag_rules, load_handoff_rules, today
from .translate import detect_language
from .retrieve import Retriever
from .router import QUEUE_NAMES, assign_queue, route
from .validator import US_ONLY, Verdict, validate

# Starting text for a hand-off the expert answers personally. The [EXPERT: ...] note must be replaced before
# sending (the expert screen and the API refuse it), so no customer is promised a follow-up nobody sends.
HANDOFF_EN = {
    "expert": "Thanks for your question. [EXPERT: no policy answers this one, write the answer yourself]",
    "care": "Thanks for reaching out about your order. [EXPERT: this needs the order details, answer personally]",
}
SAFE_HANDOFF = HANDOFF_EN["expert"]
RETURN_FACTS = {"R-01", "R-02"}   # standard and holiday return windows
CUSTOM_RETURN = "R-03"             # custom pieces: no returns, no cancellation


@dataclass
class Result:
    question: str
    reply: str
    handoff: bool
    handoff_reason: str | None
    priority: str
    queue: str
    queue_reason: str
    decision: str              # ANSWER | ASK | HANDOFF | FLAG
    decision_reason: str
    decision_by: str           # rules | model | validator : who made the final call
    card: dict
    clarifying_question: str | None
    question_en: str | None
    language: str
    cited_facts: list[dict[str, str]]
    status: str            # approved | approved_after_retry | blocked_fallback
    validator_errors: list[str] = field(default_factory=list)
    router_rules: list[str] = field(default_factory=list)
    retrieved: list[str] = field(default_factory=list)
    expired_matched: list[str] = field(default_factory=list)
    drafter: str = ""
    latency_ms: int = 0
    evidence: list = field(default_factory=list)   # sentence -> fact map (see evidence.py)
    usage: dict = field(default_factory=dict)      # tokens + estimated $ of the API calls for this draft

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class Copilot:
    def __init__(self, drafter: Any = None):
        self.facts = load_facts()
        self.rules = load_handoff_rules()
        self.flag_rules = load_flag_rules()
        self.retriever = Retriever(self.facts)
        if drafter is None:
            # with a key: Claude, falling back to the offline baseline while the API is down (see resilience.py)
            drafter = ResilientDrafter(ClaudeDrafter(), BaselineDrafter()) if os.getenv("ANTHROPIC_API_KEY") else BaselineDrafter()
        self.drafter = drafter

    def ask(self, question: str, history: list[dict] | list[str] | None = None) -> Result:
        """`history`: earlier turns of this conversation, oldest first: [{"customer": str, "agent": str|None}]
        (plain strings are accepted as customer messages)."""
        t0 = time.perf_counter()
        if hasattr(self.drafter, "calls"):
            self.drafter.calls = []
        on = today()
        history = [h if isinstance(h, dict) else {"customer": h, "agent": None} for h in (history or [])]
        card = extract_card([h["customer"] for h in history] + [question])
        r = route(question, self.rules)
        hits = self.retriever.search(question, k=6)
        valid = [f for f, _ in hits if f.status(on) == "valid"]
        expired = [f for f, _ in hits if f.status(on) != "valid"]
        valid = self._card_aware(valid, card, on)

        # A seasonal rule is the best match but it has expired: don't guess, hand off.
        # (also when it is nearly as relevant as the top hit, e.g. "holiday return window" in February)
        stale = [f for f, s in hits[:3] if f.status(on) != "valid" and s >= 0.6 * hits[0][1]]
        if stale:
            r.handoff = True
            r.rule_ids.append("HO-STALE-POLICY")
            r.reasons.append(f"matching seasonal policy {stale[0].id} is no longer valid; policy may be outdated")

        assign_queue(question, r, [f for f, _ in hits], card.has_order.value)
        d = decide(question, card, r, valid, self.flag_rules)
        q_en = question if detect_language(question) == "en" else None

        # FLAG and ASK never need the LLM: the reply is fixed and the expert decides.
        if d.kind == FLAG:
            draft = {"reply": FLAG_REPLY, "cited_facts": [], "handoff": True, "handoff_reason": d.reason,
                     "clarifying_question": None, "question_en": q_en}
            return self._result(question, draft, r, hits, expired, "approved", [], "rule", t0, d, card)
        if d.kind == ASK:
            draft = {"reply": d.ask_text, "cited_facts": [d.asked_for_fact], "handoff": False, "handoff_reason": None,
                     "clarifying_question": d.ask_text, "question_en": q_en}
            return self._result(question, draft, r, hits, expired, "approved", [], "rule", t0, d, card)

        # Cost saver: no LLM call when there is nothing useful to draft: a missing package (urgent, never speculate)
        # or nothing in the knowledge base matched. An upset customer still gets a draft: in the pilot test the
        # model's apology + "no discount I can promise" draft was sent unchanged.
        if (r.handoff and "HO-MISSING-PACKAGE" in r.rule_ids) or not valid:
            draft = {"reply": HANDOFF_EN[r.queue], "cited_facts": [], "handoff": True,
                     "handoff_reason": "; ".join(r.reasons) or "no matching policy", "clarifying_question": None,
                     "question_en": q_en}
            return self._result(question, draft, r, hits, expired, "approved", [], "rule", t0, d, card)

        try:
            draft, raw = self.drafter.draft(question, valid[:5], r, on, expired, card=card, history=history)
            # Second line of defence: keyword rules miss new wordings of an attack; the model can still flag it.
            if str(draft.get("decision", "")).upper() == "FLAG":
                d = Decision(FLAG, draft.get("handoff_reason") or "the model flagged a manipulation attempt the rules missed")
                draft = {"reply": FLAG_REPLY, "cited_facts": [], "handoff": True, "handoff_reason": d.reason,
                         "clarifying_question": None, "question_en": draft.get("question_en") or q_en}
                return self._result(question, draft, r, hits, expired, "approved", [],
                                    getattr(self.drafter, "name", "custom"), t0, d, card, "model")
            verdict = validate(draft, question, valid[:5], r, on, card, history)
        except Exception as exc:  # unparseable output, network error...
            draft, raw = {}, ""
            verdict = Verdict(False, [f"draft_failed: {exc.__class__.__name__}: {str(exc)[:160]}"])
        status = "approved"
        if not verdict.ok:
            first_errors = verdict.errors
            try:
                draft, raw = self.drafter.draft(question, valid[:5], r, on, expired, card=card, history=history,
                                                feedback="; ".join(first_errors), previous=raw)
                verdict = validate(draft, question, valid[:5], r, on, card, history)
            except Exception as exc:  # bad JSON twice, network error...
                verdict.errors.append(f"draft_failed: retry {exc.__class__.__name__}: {str(exc)[:160]}")
            status = "approved_after_retry" if verdict.ok else "blocked_fallback"
            # keep what the validator caught on the first draft, also when the retry fixed it
            # (it used to be dropped, so "approved after retry" rows in the first Claude eval had no reason)
            verdict.errors = first_errors + [e for e in verdict.errors if e not in first_errors]

        if status == "blocked_fallback":
            draft = {"reply": HANDOFF_EN[r.queue], "cited_facts": [], "handoff": True,
                     "handoff_reason": "draft failed validation twice", "clarifying_question": None,
                     "question_en": draft.get("question_en")}
            r.handoff = True

        # The model can raise urgency (never lower it): keyword rules missed "my package was signed for by
        # someone I don't know" in eval and an angry Turkish message in the pilot test.
        if status != "blocked_fallback" and draft.get("urgent") is True and r.priority != "urgent":
            r.priority = "urgent"
            r.reasons.append("the model marked it urgent (upset customer, missing package or a close date)")

        # Layered decision: rules decided first; the model can still ASK or hand off; the validator can block.
        by = "rules"
        if status == "blocked_fallback":
            d, by = Decision(HANDOFF, "blocked by the validator twice"), "validator"
        elif d.kind == ANSWER and draft.get("decision") == "ASK":
            d, by = Decision(ASK, "the model found a missing customer fact the rules did not anticipate"), "model"
        elif d.kind == ANSWER and draft["handoff"]:
            d, by = Decision(HANDOFF, draft.get("handoff_reason") or "the drafter could not answer from the policy facts"), "model"
        return self._result(question, draft, r, hits, expired, status,
                            [] if status == "approved" else verdict.errors, getattr(self.drafter, "name", "custom"), t0,
                            d, card, by, history=history)

    def _card_aware(self, valid: list[Fact], card: CustomerCard, on) -> list[Fact]:
        """The card changes which policy applies, so the rule that decides the answer goes first even if retrieval
        ranked it lower: the international rule for customers outside the US, the custom rule for custom pieces."""
        def first(fid: str, facts: list[Fact]) -> list[Fact]:
            f = next((x for x in self.facts if x.id == fid and x.status(on) == "valid"), None)
            return facts if f is None else [f] + [x for x in facts if x.id != fid]

        top = {f.id for f in valid[:5]}
        # outside the US: resizing and lifetime warranty are not offered
        if card.country.value not in (None, "US") and top & US_ONLY:
            valid = first("S-03", valid)
        # a custom piece: the custom rule overrides the (holiday) return window
        if card.is_custom.value is True and top & RETURN_FACTS:
            valid = first(CUSTOM_RETURN, valid)
        return valid

    def _result(self, question, draft, r, hits, expired, status, errors, drafter_name, t0,
                d: Decision, card: CustomerCard, decision_by: str = "rules", history: list[dict] | None = None) -> Result:
        by_id = {f.id: f for f in self.facts}
        said = " ".join([h.get("customer", "") for h in history or []] + [question])
        return Result(
            question=question,
            reply=draft["reply"],
            handoff=bool(draft["handoff"]),
            handoff_reason=draft.get("handoff_reason"),
            priority=r.priority,
            queue=r.queue,
            queue_reason=r.queue_reason,
            decision=d.kind,
            decision_reason=d.reason,
            decision_by=decision_by,
            card=card.to_dict(),
            clarifying_question=draft.get("clarifying_question"),
            question_en=draft.get("question_en") or (question if detect_language(question) == "en" else None),
            language=detect_language(question),
            cited_facts=[{"id": fid, "source": by_id[fid].source, "text": by_id[fid].text}
                         for fid in draft["cited_facts"] if fid in by_id],
            status=status,
            validator_errors=errors,
            router_rules=r.rule_ids,
            retrieved=[f.id for f, _ in hits],
            expired_matched=[f.id for f in expired],
            drafter=drafter_name,
            latency_ms=int((time.perf_counter() - t0) * 1000),
            usage=total(list(getattr(self.drafter, "calls", []))),
            # fixed rule replies (FLAG, ASK, plain handoff) are wording we wrote, not claims from a model
            evidence=[] if drafter_name == "rule" or d.kind == FLAG else evidence_map(
                draft["reply"], [by_id[f] for f in draft["cited_facts"] if f in by_id],
                [f for f in self.facts if f.status(today()) == "valid"], said),
        )
