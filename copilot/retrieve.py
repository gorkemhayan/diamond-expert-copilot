"""Small BM25 retriever over policy facts. No embeddings, no external service, fully explainable."""

from __future__ import annotations

import math
import re
from collections import Counter

from .kb import Fact, normalize

STOP = set("""a an the is are was were be to of in on for and or i you we it my your our me can do does did
will would should could with at by from this that what when how if any have has please there their they
""".split())

# Customers say "send it back", policies say "return".
SYNONYMS = {
    "send back": "return", "refund": "return", "money back": "return", "returning": "return",
    "resizing": "resize", "resized": "resize", "sizing": "resize", "smaller": "resize", "bigger": "resize",
    "delivery": "shipping", "deliver": "shipping", "ship": "shipping", "shipped": "shipping",
    "arrive": "shipping", "postal": "shipping", "installments": "financing", "monthly": "financing",
    "abroad": "international", "overseas": "international", "europe": "international",
    "poland": "international poland", "germany": "international germany", "uk": "international",
    "custom-made": "custom", "bespoke": "custom", "personalized": "custom",
    "cheaper": "price match", "competitor": "price match", "xmas": "christmas",
    # fit words mean resizing, not returns
    "loose": "too big resize", "too loose": "too big resize", "tight": "too small resize", "too tight": "too small resize",
    "fastest": "shipping overnight", "quickest": "shipping overnight", "express": "shipping overnight",
}

# Turkish testers: map common words (by stem) to the English policy vocabulary.
TR_STEMS = {
    "iade": "return refund", "geri gönder": "return send back", "geri ver": "return", "para iade": "refund return",
    "değişim": "exchange", "değiştir": "exchange", "ölçü": "resize ring size", "beden": "ring size resize",
    "küçült": "resize", "büyüt": "resize",
    # "büyük geldi" = it is too big (not "it arrived"): fit words outweigh the "gel" -> arrive mapping
    # word starts, so "küçük gelirse / geldi / gelecek / gelmiş" all count (pilot: "küçük gelirse" found no resizing)
    "büyük gel": "too big resize ring size resize", "küçük gel": "too small resize ring size resize",
    "bol gel": "too big resize ring size resize", "dar gel": "too small resize ring size resize",
    "buyuk gel": "too big resize ring size resize", "kucuk gel": "too small resize ring size resize",
    "olmazsa": "fit size resize", "uymazsa": "fit size resize", "olmadı": "fit size", "kargo": "shipping", "teslimat": "shipping delivery",
    "gönderim": "shipping", "gönderi": "shipping", "yetiş": "arrive delivery", "gel": "arrive",
    "ücretsiz": "free", "bedava": "free", "taksit": "financing monthly installments financing", "kredi kart": "credit card",
    "havale": "wire transfer", "eft": "wire transfer", "kart": "card", "ödeme": "payment",
    "polonya": "poland international", "almanya": "germany international", "türkiye": "international",
    "yurt dışı": "international abroad", "yurtdışı": "international abroad", "gümrük": "customs duties",
    "vergi": "tax customs", "özel tasarım": "custom design", "kişiye özel": "custom", "tasarla": "custom design",
    "garanti": "warranty lifetime", "temizl": "cleaning maintenance", "bakım": "maintenance cleaning",
    "indirim": "discount", "kupon": "coupon", "ucuz": "cheaper price match", "rakip": "competitor price match",
    "fiyat": "price", "iptal": "cancel", "sertifika": "certificate report", "video": "video",
    "karat": "carat diamond", "pırlanta": "diamond", "elmas": "diamond", "yüzük": "ring",
    "sigorta": "insurance", "posta kutu": "po box", "ofis": "office address", "iş yer": "office address",
    "adres": "address", "imza": "signature", "cumartesi": "saturday", "gece": "overnight",
    "laboratuvar": "lab", "doğal": "natural", "yatırım": "investment", "kayb": "lost", "takip": "tracking",
    "ne kadar sür": "how long timeline", "kaç gün": "how long days", "hafta": "weeks", "telefon": "phone contact",
    "yılbaşı": "christmas holiday", "noel": "christmas holiday", "tamir": "repair maintenance",
}


def tokenize(text: str) -> list[str]:
    t = normalize(text)
    for k, v in TR_STEMS.items():
        if k in t:
            t += f" {v}"
    for k, v in SYNONYMS.items():
        t = re.sub(rf"\b{re.escape(k)}\b", f"{k} {v}", t)
    # strip sentence dots ("resize." != "resize") but keep decimals like 6.5
    words = (w.strip(".") for w in re.findall(r"[a-z0-9$%.]+", t))
    return [w for w in words if w not in STOP and len(w) > 1]


class Retriever:
    def __init__(self, facts: list[Fact], k1: float = 1.4, b: float = 0.6):
        self.facts = facts
        # keywords count twice: they are the words customers actually use
        self.docs = [tokenize(f"{f.topic} {f.text} {' '.join(f.keywords)} {' '.join(f.keywords)}") for f in facts]
        self.avgdl = sum(map(len, self.docs)) / max(len(self.docs), 1)
        self.k1, self.b = k1, b
        df = Counter(w for d in self.docs for w in set(d))
        n = len(self.docs)
        self.idf = {w: math.log(1 + (n - c + 0.5) / (c + 0.5)) for w, c in df.items()}

    def search(self, query: str, k: int = 5, min_score: float = 1.0) -> list[tuple[Fact, float]]:
        q = tokenize(query)
        scored = []
        for fact, doc in zip(self.facts, self.docs):
            tf = Counter(doc)
            s = 0.0
            for w in q:
                if w in tf:
                    s += self.idf[w] * tf[w] * (self.k1 + 1) / (tf[w] + self.k1 * (1 - self.b + self.b * len(doc) / self.avgdl))
            if s >= min_score:
                scored.append((fact, round(s, 2)))
        scored.sort(key=lambda x: -x[1])
        return scored[:k]
