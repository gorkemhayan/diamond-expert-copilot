"""Mask personal data before it reaches the model, the database or the expert screen (KVKK / GDPR: data minimisation).

The copilot never needs a phone number, e-mail, card number, IBAN or national ID to answer a policy question,
so these are replaced by placeholders like [phone] at the door (the /api/ask endpoint), before anything else runs.
Prices, dates, ring sizes and order numbers are left alone: they carry meaning for the answer.
"""

from __future__ import annotations

import re

EMAIL = re.compile(r"(?<![\w.+-])[\w.+-]+@[\w-]+(\.[\w-]+)+(?![\w-])")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,4})?\b", re.I)
# a run of digits with optional spaces / dashes / dots / brackets, optional leading +
DIGIT_RUN = re.compile(r"(?<![\w$€£₺%.,/-])\+?\(?\d[\d \-.()]{7,}\d(?![\w%/-])")
CURRENCY_BEFORE = re.compile(r"[$€£₺]\s*$|(usd|eur|pln|try|tl|dolar|euro)\s*$", re.I)
PHONE_WORD = re.compile(r"(phone|tel|call|text|whatsapp|mobile|cell|telefon|numaram|cep|ara|arayın|arar)\W{0,3}(\w+\W{1,3}){0,2}$", re.I)
CURRENCY_AFTER = re.compile(r"^\s*([$€£₺]|usd|eur|pln|try|tl\b|dolar|euro|zł)", re.I)


def _luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def _tc_kimlik(d: str) -> bool:
    """Turkish national ID checksum (11 digits, first not 0)."""
    if len(d) != 11 or d[0] == "0":
        return False
    n = [int(c) for c in d]
    return (sum(n[0:9:2]) * 7 - sum(n[1:8:2])) % 10 == n[9] and sum(n[:10]) % 10 == n[10]


def _pesel(d: str) -> bool:
    """Polish national ID checksum (11 digits)."""
    if len(d) != 11:
        return False
    w = [1, 3, 7, 9, 1, 3, 7, 9, 1, 3]
    return (10 - sum(int(a) * b for a, b in zip(d, w)) % 10) % 10 == int(d[10])


def _kind(raw: str, before: str = "") -> str | None:
    digits = re.sub(r"\D", "", raw)
    if 13 <= len(digits) <= 19 and _luhn(digits):
        return "card number"
    if len(digits) == 11 and (_tc_kimlik(digits) or _pesel(digits)):
        return "ID number"
    if 9 <= len(digits) <= 15 and (raw.lstrip().startswith(("+", "(", "0")) or re.search(r"[ \-.]", raw.strip())
                                   or PHONE_WORD.search(before)):
        # phone-shaped: international prefix, trunk 0, or grouped digits. A bare 10-digit run is more likely an order number.
        return "phone"
    return None


def mask(text: str) -> tuple[str, list[str]]:
    """Returns (masked text, sorted kinds found). Idempotent: masking twice changes nothing."""
    found: list[str] = []

    def sub(kind: str):
        def f(m: re.Match) -> str:
            found.append(kind)
            return f"[{kind}]"
        return f

    text = EMAIL.sub(sub("email"), text)

    def iban(m: re.Match) -> str:
        s = re.sub(r"\s", "", m.group(0))
        if len(s) >= 15 and any(c.isdigit() for c in s[4:]):
            found.append("IBAN")
            return "[IBAN]"
        return m.group(0)
    text = IBAN.sub(iban, text)

    def digits(m: re.Match) -> str:
        raw = m.group(0)
        before, after = text[:m.start()], text[m.end():]
        if CURRENCY_BEFORE.search(before) or CURRENCY_AFTER.search(after):
            return raw   # a price
        k = _kind(raw, before)
        if k is None:
            return raw
        found.append(k)
        # keep the whitespace that the greedy match swallowed at the edges
        return raw[: len(raw) - len(raw.lstrip())] + f"[{k}]" + raw[len(raw.rstrip()):]
    text = DIGIT_RUN.sub(digits, text)
    return text, sorted(set(found))
