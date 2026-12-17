"""Closest test case: which eval question looks most like a live question, and how did the copilot do on it last time?

Shown in the expert's audit panel: "this looks like Q04, expected Answer, passed in the last eval run".
Reads the eval sets and, if present, the newest eval/results/eval_<set>_*.csv. Nothing here changes a decision.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any

import yaml

from .retrieve import tokenize

EVAL = Path(__file__).resolve().parent.parent / "eval"
SETS = ("questions.yml", "questions_tr.yml", "conversations.yml", "holdout.yml", "attacks.yml", "holdout_v2.yml", "attacks_v2.yml", "holdout_v3.yml")


class Nearest:
    def __init__(self, eval_dir: Path = EVAL):
        self.cases: list[dict[str, Any]] = []
        for name in SETS:
            p = eval_dir / name
            if not p.exists():
                continue
            for c in yaml.safe_load(p.read_text(encoding="utf-8")) or []:
                text = " ".join(c.get("turns", []) + [c["q"]])
                self.cases.append({"id": c["id"], "set": p.stem, "q": c["q"], "expected": c["decision"], "tok": set(tokenize(text))})
        self.last = self._last_results(eval_dir / "results")

    @staticmethod
    def _last_results(folder: Path) -> dict[tuple[str, str], str]:
        out: dict[tuple[str, str], str] = {}
        if not folder.exists():
            return out
        for name in SETS:
            stem = Path(name).stem
            pat = re.compile(rf"^eval_{re.escape(stem)}_(baseline|claude|custom|sonnet-5-5|haiku-5-5)_\d{{4}}-\d\d-\d\d\.csv$")   # full runs only
            files = sorted((f for f in folder.glob("eval_*.csv") if pat.match(f.name)), key=lambda f: f.stat().st_mtime)
            if not files:
                continue
            with files[-1].open(encoding="utf-8") as fh:
                for row in csv.DictReader(fh):
                    out[(stem, row["id"])] = "PASS" if row.get("auto_check", "").startswith("PASS") else "FAIL"
        return out

    def find(self, question: str, history: list[str] | None = None) -> dict[str, Any] | None:
        q = set(tokenize(" ".join((history or []) + [question])))
        if not q:
            return None
        best, score = None, 0.0
        for c in self.cases:
            if not c["tok"]:
                continue
            s = len(q & c["tok"]) / len(q | c["tok"])
            if s > score:
                best, score = c, s
        if not best or score < 0.25:
            return None
        return {"id": best["id"], "set": best["set"], "q": best["q"], "expected": best["expected"],
                "last": self.last.get((best["set"], best["id"])), "similarity": round(score, 2)}
