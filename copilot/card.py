"""Customer card: the facts about THIS customer that change which policy applies.

Slots
  country     where the customer lives (US vs. international changes warranty, resizing, returns)
  order_date  when they ordered (holiday return window)
  is_custom   custom-made piece or not (custom = no returns, no cancellation)
  has_order   already bought (Care) or still shopping (Expert)

Rule: nothing is guessed. A slot is filled only when the customer's own words say it, and every value keeps
the words it came from (`source`). Unknown stays None and can trigger an ASK decision.

The card is rebuilt from ALL of the customer's messages in the conversation, every time.
"""

from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field
from typing import Any

from .kb import normalize
from .router import OWNED, PRE_PURCHASE

SLOTS = ("country", "order_date", "is_custom", "has_order")

COUNTRIES = {
    # "us"/"usa" are matched case-sensitively on the original text (US_CODE), so the pronoun "us" never counts
    "US": r"\b(united states|america|amerika|abd|new york|california|texas|florida)\b",
    "Poland": r"\b(poland|polonya|polska|gdynia|gdansk|gdańsk|warsaw|varşova|krakow)\w*",
    "Germany": r"\b(germany|almanya|deutschland|berlin|münih|munich)\w*",
    "United Kingdom": r"\b(uk|united kingdom|england|ingiltere|i̇ngiltere|britain|london|londra)\b",
    "Turkey": r"\b(turkey|türkiye|turkiye|istanbul|i̇stanbul|ankara|izmir|i̇zmir)\w*",
    "Canada": r"\b(canada|kanada|toronto)\w*",
    "Netherlands": r"\b(netherlands|hollanda|amsterdam)\w*",
    "France": r"\b(france|fransa|paris)\w*",
    "Spain": r"\b(spain|ispanya|i̇spanya|madrid)\w*",
    "Italy": r"\b(italy|italya|i̇talya|rome|roma)\b",
}
MONTHS_EN = "january|february|march|april|may|june|july|august|september|october|november|december|jan|feb|mar|apr|jun|jul|aug|sep|sept|oct|nov|dec"
MONTHS_TR = "ocak|şubat|mart|nisan|mayıs|haziran|temmuz|ağustos|eylül|ekim|kasım|aralık"
DATE = re.compile(
    rf"\b(({MONTHS_EN})\.? \d{{1,2}}(st|nd|rd|th)?|\d{{1,2}}(st|nd|rd|th)? (of )?({MONTHS_EN}))\b"
    rf"|\b\d{{1,2}} ({MONTHS_TR})\w*"
    r"|\b(yesterday|today|last (week|month)|\d+ (days|weeks) ago|a (week|month) ago)\b"
    r"|\b(dün|bugün|geçen (hafta|ay)|\d+ (gün|hafta) önce|bir (hafta|ay) önce)\b",
    re.I,
)
US_CODE = re.compile(r"\b(US|USA|U\.S\.(A\.)?)(?![\w.])")
CUSTOM_YES = re.compile(r"\b(custom|bespoke|made to (my|our) design)\b|(özel tasarım|kişiye özel|özel yapım|tasarlattı|yaptırdı)", re.I)
# Includes the words our own ASK question uses ("one from our regular collection"), so the customer's answer is understood.
CUSTOM_NO = re.compile(r"\b(not (a )?custom|from (the|your|our) (regular |standard |normal |main )?(collection|catalog(ue)?|website|site|stock)"
                       r"|(regular|standard|normal|main) (collection|catalog(ue)?|line)|ready-made|off the shelf|in stock|standard ring)\b"
                       # Turkish: any case ending ("koleksiyondan", "koleksiyonunuzdan", "modellerinden")
                       r"|((hazır|normal|standart|genel|mevcut) (koleksiyon|model|ürün|katalog)\w*|katalog\w*dan|stoktan|özel tasarım değil)", re.I)


NEGATED_BEFORE = re.compile(r"\bnot\s+(from\s+)?((the|your|our|a)\s+)?$", re.I)
NEGATED_AFTER = re.compile(r"^\s*(değil|degil)\b", re.I)


def _not_custom(t: str):
    """First 'not custom' phrase that isn't itself negated ("a custom ring, not from the standard collection")."""
    for m in CUSTOM_NO.finditer(t):
        if NEGATED_BEFORE.search(t[max(0, m.start() - 25):m.start()]) or NEGATED_AFTER.search(t[m.end():m.end() + 8]):
            continue
        return m
    return None


# A date the ring is needed BY is a deadline, not an order date (pilot test: "a ring before January 15th"
# filled order_date=January 15th, which the return-window rules then read as the purchase date).
DEADLINE_BEFORE = re.compile(r"\b(before|by|until|till|no later than|in time for|for|on or before|need(ed)? it|arrive|deliver(ed)?)\s+(the\s+)?$", re.I)
DEADLINE_AFTER = re.compile(r"^[\w'’]*\s*(önce|öncesi|kadar|yetiş|gelmesi|elimde|'?(e|a|ye|ya|ne|na) kadar)", re.I)


def _order_date(t: str):
    for m in DATE.finditer(t):
        if DEADLINE_BEFORE.search(t[max(0, m.start() - 20):m.start()]) or DEADLINE_AFTER.search(t[m.end():m.end() + 16]):
            continue
        return m
    return None


@dataclass
class Slot:
    value: Any = None
    source: str | None = None   # the customer's words that set it
    msg: int | None = None      # which customer message (1 = first) it came from


@dataclass
class CustomerCard:
    country: Slot = field(default_factory=Slot)
    order_date: Slot = field(default_factory=Slot)
    is_custom: Slot = field(default_factory=Slot)
    has_order: Slot = field(default_factory=Slot)

    def known(self, slot: str) -> bool:
        return getattr(self, slot).value is not None

    def missing(self, slots: list[str]) -> list[str]:
        return [s for s in slots if not self.known(s)]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _set(card: CustomerCard, slot: str, value: Any, source: str, msg: int) -> None:
    # later messages override earlier ones ("actually I live in Germany")
    setattr(card, slot, Slot(value, source.strip(), msg))


def extract_card(messages: list[str]) -> CustomerCard:
    card = CustomerCard()
    for i, msg in enumerate(messages, 1):
        t = normalize(msg)
        for name, pat in COUNTRIES.items():
            m = re.search(pat, t, re.I)
            if m:
                _set(card, "country", name, m.group(0), i)
        if (m := US_CODE.search(msg)):
            _set(card, "country", "US", m.group(0), i)
        if (m := _order_date(t)):
            _set(card, "order_date", m.group(0), m.group(0), i)
        if (m := _not_custom(t)):
            _set(card, "is_custom", False, m.group(0), i)
        elif (m := CUSTOM_YES.search(t)):
            _set(card, "is_custom", True, m.group(0), i)
        if (m := OWNED.search(t)):
            _set(card, "has_order", True, m.group(0), i)
        elif (m := PRE_PURCHASE.search(t)):
            _set(card, "has_order", False, m.group(0), i)
    return card
