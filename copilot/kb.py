"""Load policy facts and handoff rules; know which facts are still valid today."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import yaml

KB_DIR = Path(os.getenv("COPILOT_KB_DIR", Path(__file__).resolve().parent.parent / "kb"))


def today() -> date:
    """`COPILOT_TODAY=2027-02-01` lets you replay the demo as if it were another day."""
    forced = os.getenv("COPILOT_TODAY")
    return date.fromisoformat(forced) if forced else date.today()


@dataclass
class Fact:
    id: str
    topic: str
    text: str
    source: str
    fetched_at: str
    keywords: list[str] = field(default_factory=list)
    valid_from: str | None = None
    valid_until: str | None = None
    requires: list[str] = field(default_factory=list)

    def status(self, on: date | None = None) -> str:
        on = on or today()
        if self.valid_until and on > date.fromisoformat(self.valid_until):
            return "expired"
        if self.valid_from and on < date.fromisoformat(self.valid_from):
            return "not_yet_valid"
        return "valid"

    def as_context(self) -> str:
        window = ""
        if self.valid_until:
            window = f" [time-limited: valid {self.valid_from or '?'} to {self.valid_until}]"
        return f"[{self.id}] ({self.topic}){window} {self.text} (source: {self.source}, read {self.fetched_at})"


@dataclass
class HandoffRule:
    id: str
    reason: str
    priority: str
    patterns: list[re.Pattern]


def load_facts(path: Path | None = None) -> list[Fact]:
    data = yaml.safe_load((path or KB_DIR / "policies.yml").read_text(encoding="utf-8"))
    default_fetched = data.get("defaults", {}).get("fetched_at", "")
    facts, seen = [], set()
    for raw in data["facts"]:
        if raw["id"] in seen:
            raise ValueError(f"duplicate fact id {raw['id']}")
        seen.add(raw["id"])
        facts.append(Fact(
            id=raw["id"], topic=raw["topic"], text=" ".join(raw["text"].split()), source=raw["source"],
            fetched_at=str(raw.get("fetched_at", default_fetched)), keywords=raw.get("keywords", []),
            valid_from=raw.get("valid_from"), valid_until=raw.get("valid_until"),
            requires=list(raw.get("requires", [])),
        ))
    return facts


def normalize(text: str) -> str:
    """Casefold that also works for Turkish (İ -> i, I stays i)."""
    return text.replace("İ", "i").casefold().replace("i\u0307", "i")


_TURKISH_TO_ASCII = str.maketrans("çğıöşü", "cgiosu")


def fold_turkish(text: str) -> str:
    """Normalize, then drop Turkish letters, so text typed without them ("soylemisti") still matches."""
    return normalize(text).translate(_TURKISH_TO_ASCII)


def load_handoff_rules(path: Path | None = None) -> list[HandoffRule]:
    """Blocks with the same id (e.g. English + Turkish patterns) are merged into one rule."""
    data = yaml.safe_load((path or KB_DIR / "handoff_rules.yml").read_text(encoding="utf-8"))
    merged: dict[str, HandoffRule] = {}
    for r in data["rules"]:
        pats = [re.compile(p, re.I) for p in r["patterns"]]
        if r["id"] in merged:
            merged[r["id"]].patterns.extend(pats)
        else:
            merged[r["id"]] = HandoffRule(r["id"], r["reason"], r.get("priority", "normal"), pats)
    return list(merged.values())


def load_flag_rules(path: Path | None = None) -> list[HandoffRule]:
    """Manipulation patterns (same shape as handoff rules), folded with fold_turkish: match them on folded text."""
    rules = load_handoff_rules(path or KB_DIR / "flag_rules.yml")
    for r in rules:
        r.patterns = [re.compile(p.pattern.translate(_TURKISH_TO_ASCII), re.I) for p in r.patterns]
    return rules
