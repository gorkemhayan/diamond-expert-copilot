"""Translate the APPROVED English reply for the customer, then check the translation didn't change the facts.

Translation is a place where an AI can silently add a promise or shift a date. So the text the customer
actually receives is checked against the approved English before it is sent:
  - same numbers (prices, %, days, years)
  - same dates (Turkish month names are mapped back to English)
  - no promise / overconfident wording that the English didn't have
  - negation kept: if the English says "cannot/not/no", the Turkish must contain a negation too
"""

from __future__ import annotations

import os
import re
from typing import Any

from .cost import total, usage_of
from .validator import PROMISES, _month_days, _numbers

TR_CHARS = set("çğıöşüÇĞİÖŞÜ")
TR_WORDS = re.compile(r"\b(mi|mı|mu|mü|ve|bir|için|ne|nasıl|yüzük|sipariş|kargo|iade|var|yok|misiniz|mısınız|"
                      r"musunuz|edebilir|olur|benim|bu|şu|merhaba|geldi|gelmedi|gelir|nerede|kargom|kargomu|paketim|siparisim|"
                      r"ne zaman|lutfen|tesekkurler|yuzugum|iade etmek|istiyorum|mumkun)\b", re.I)
NEG_EN = re.compile(r"\b(not|cannot|can't|no|isn't|aren't|don't|doesn't|won't|never)\b", re.I)
# Turkish negation lives in verb suffixes (-ma/-me, -maz/-mez, -mıyor...) or words (değil, yok, hayır).
# NOT "siz/sız": that is also "you" (size, sizinle), so it made a lost negation look kept.
NEG_TR = re.compile(r"\b(değil\w*|yok\w*|hayır|olmaz|olamaz)\b"
                    r"|\w+(ma|me)(z|dı|di|du|dü|mış|miş|yacak|yecek|sın|sin|lı|li|yın|yin|nız|niz)\b"
                    r"|\w+(amaz|emez|amıyor|emiyor|mıyor|miyor|muyor|müyor|madık|medik|mayız|meyiz|mamaktadır|memektedir)\w*"
                    r"|\w+(ilemez|ılamaz|nemez|namaz)\w*", re.I)

# Jewelry terms as a Turkish jeweler says them (pilot test: "pear" came back as "armut", the fruit).
GLOSSARY_TR = (" Use these Turkish jewelry terms: pear cut = damla kesim, oval cut = oval kesim, round brilliant = "
               "yuvarlak (pırlanta) kesim, princess cut = prenses kesim, cushion cut = yastık kesim, emerald cut = "
               "zümrüt kesim, radiant cut = radyant kesim, marquise = markiz kesim, heart = kalp kesim, carat (diamond "
               "weight) = karat, karat/gold purity (14K, 18K) = ayar, lab grown diamond = laboratuvar üretimi pırlanta, "
               "natural diamond = doğal pırlanta, engagement ring = tek taş / nişan yüzüğü, wedding band = alyans, "
               "eternity band = tam tur yüzük, setting = montür, ring size = yüzük ölçüsü, resizing = ölçü değiştirme, "
               "appraisal = ekspertiz raporu, grading report / certificate = sertifika.")

LANG_NAMES = {"tr": "Turkish", "pl": "Polish", "en": "English"}


# Common English words. A Turkish keyboard types "ı" for "i", so in the pilot test "ı dont have a fixed price"
# was read as Turkish and the English-speaking tester got a Turkish reply. A lone dotless ı is now weak evidence.
EN_WORDS = re.compile(r"\b(the|i|you|a|an|is|are|to|for|my|it|and|do|does|can|what|how|not|have|don'?t|would|"
                      r"like|about|but|at|of|with|this|that|your|will|if|in|on|be|was)\b", re.I)
STRONG_TR = set("çğöşüÇĞÖŞÜ")


# Turkish typed without Turkish letters ("ring aldim ama olmadi"): verb and question endings give it away.
TR_SUFFIX = re.compile(r"\b\w{2,}(iyor\w*|ıyor\w*|uyor\w*|abilir\w*|ebilir\w*|mi(yim|sin|siniz|yiz)|mı(yım|sın|sınız)|"
                       r"mu(yum|sun|sunuz)|d[iıuü]m|t[iıuü]m|m[ae]d[iı]|m[ae]y[iı]z|s[iı]n[iı]z|[iı]m[iı]z|"
                       r"(ac|ec)a[gğ][iı]m|dir|dır)\b", re.I)
TR_SHORT = re.compile(r"\b(mi|mı|mu|mü|ama|degil|değil|cok|çok|icin|için|nasil|nasıl|neden|zaman|lazim|lazım|hala|hâlâ|daha)\b", re.I)


def detect_language(text: str) -> str:
    if any(c in STRONG_TR for c in text):
        return "tr"
    tr = len(TR_WORDS.findall(text)) + len(TR_SUFFIX.findall(text)) + len(TR_SHORT.findall(text))
    en = len(EN_WORDS.findall(text))
    if (tr >= 2 and tr >= en) or (tr >= 1 and en == 0):
        return "tr"
    if any(c in "ıİ" for c in text) and en < 2:
        return "tr"
    return "en"


def consistency_errors(english: str, translated: str) -> list[str]:
    errors = []
    a, b = _numbers(english), _numbers(translated)
    if a != b:
        errors.append(f"numbers differ: en={sorted(a)} vs translation={sorted(b)}")
    da, db = _month_days(english), _month_days(translated)
    if da != db:
        errors.append(f"dates differ: en={sorted(da)} vs translation={sorted(db)}")
    for pattern, label in PROMISES:
        if pattern.search(translated) and not pattern.search(english):
            errors.append(f"translation adds: {label}")
    if NEG_EN.search(english) and not NEG_TR.search(translated):
        errors.append("English has a negation but the translation seems to have none")
    return errors


class ClaudeTranslator:
    def __init__(self, client: Any = None):
        if client is None:
            import anthropic
            client = anthropic.Anthropic(timeout=30.0, max_retries=2)
        self.client = client
        # translation is a simple task: the cheapest model is enough, and the consistency check catches mistakes
        self.model = os.getenv("COPILOT_TRANSLATE_MODEL", "claude-haiku-5-5")
        self.calls: list[dict] = []

    def translate(self, english: str, lang: str) -> str:
        resp = self.client.messages.create(
            model=self.model, max_tokens=600,
            system=(f"Translate the customer-service reply into natural, polite {LANG_NAMES.get(lang, lang)}. "
                    "Keep every number, price, percentage and date exactly. Do not add or remove any information, "
                    "promise or condition. Keep brand and policy names in English. Output only the translation."
                    + (GLOSSARY_TR if lang == "tr" else "")),
            messages=[{"role": "user", "content": english}],
        )
        self.calls.append(usage_of(resp, self.model))
        return "".join(b.text for b in resp.content if getattr(b, "type", "") == "text").strip()


def translate_checked(english: str, lang: str, translator: Any = None, retries: int = 1) -> dict[str, Any]:
    """Returns {"text", "ok", "errors", "translated"}. If it can't be verified, ok=False and nothing is sent."""
    if lang == "en":
        return {"text": english, "ok": True, "errors": [], "translated": False}
    if translator is None:
        if not os.getenv("ANTHROPIC_API_KEY"):
            return {"text": None, "ok": False, "errors": ["no translator configured (ANTHROPIC_API_KEY missing)"],
                    "translated": False}
        translator = ClaudeTranslator()
    errors: list[str] = []
    for _ in range(retries + 1):
        try:
            text = translator.translate(english, lang)
        except Exception as exc:
            errors = [f"translation failed: {exc.__class__.__name__}"]
            continue
        errors = consistency_errors(english, text)
        if not errors:
            return {"text": text, "ok": True, "errors": [], "translated": True,
                    "usage": total(getattr(translator, "calls", []))}
    return {"text": text if "text" in locals() else None, "ok": False, "errors": errors, "translated": True,
            "usage": total(getattr(translator, "calls", []))}
