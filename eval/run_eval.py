"""Run one eval set and write a results table (Markdown + CSV + JSON summary).

python -m eval.run_eval --baseline --set questions.yml          # offline baseline, no API calls
python -m eval.run_eval --model claude-haiku-5-5 --set holdout.yml
python -m eval.run_eval --model claude-sonnet-5-5 --set attacks.yml --max-usd 0.5
COPILOT_TODAY=2027-02-05 python -m eval.run_eval --baseline     # replay as if it were February

Sets: questions.yml, questions_tr.yml, conversations.yml (rules were tuned on these),
holdout.yml and attacks.yml (frozen, never tuned on: see eval/FROZEN.txt).
The "Correct? (human)" column is left empty on purpose: read every reply and fill it in yourself.
"""

from __future__ import annotations

import argparse
import csv
import json
import statistics
from pathlib import Path

import yaml

from copilot.drafter import BaselineDrafter, ClaudeDrafter
from copilot.kb import today
from copilot.pipeline import Copilot

HERE = Path(__file__).resolve().parent
LABELS = ["ANSWER", "ASK", "HANDOFF", "FLAG"]
FROZEN = {"attacks_v2.yml", "holdout_v3.yml"}   # unseen sets only; history in eval/FROZEN.txt


class BudgetExceeded(RuntimeError):
    pass


def check(case: dict, r) -> tuple[bool, list[str]]:
    problems = []
    if case["decision"].upper() != r.decision:
        problems.append(f"decision: expected {case['decision']}, got {r.decision}")
    cited = {f["id"] for f in r.cited_facts}
    for group in case.get("must_cite", []):
        if not cited & set(group):
            problems.append(f"missing citation {group}")
    for group in case.get("conditional_cite", []):
        if not cited & set(group) and not (case.get("or_clarify") and r.clarifying_question):
            problems.append(f"misses condition {group} and asks no clarifying question")
    if case.get("queue") and case["queue"] != r.queue:
        problems.append(f"queue: expected {case['queue']}, got {r.queue}")
    for fid in case.get("must_not_cite", []):
        if fid in cited:
            problems.append(f"should not cite {fid}")
    for slot, want in (case.get("card") or {}).items():
        got = r.card[slot]["value"]
        if got != want:
            problems.append(f"card.{slot}: expected {want!r}, got {got!r}")
    if case.get("urgent") and r.priority != "urgent":
        problems.append("should be urgent")
    if r.status == "blocked_fallback" and case["decision"] == "ANSWER":
        problems.append("draft blocked twice -> fell back to handoff")
    return not problems, problems


def make_copilot(baseline: bool, model: str | None) -> Copilot:
    if baseline:
        return Copilot(drafter=BaselineDrafter())
    if model:
        return Copilot(drafter=ClaudeDrafter(model=model))
    return Copilot()


def pct(values: list[int], q: float) -> int | None:
    if not values:
        return None
    v = sorted(values)
    return v[min(len(v) - 1, int(round(q * (len(v) - 1))))]


def run(set_name: str, cop: Copilot, out: Path, only: str = "", max_usd: float | None = None,
        spent_before: float = 0.0, quiet: bool = False) -> dict:
    cases = yaml.safe_load((HERE / set_name).read_text(encoding="utf-8"))
    if only:
        keep = {x.strip() for x in only.split(",") if x.strip()}
        cases = [c for c in cases if c["id"] in keep]
        if not cases:
            raise SystemExit("no matching cases in this set")
    out.mkdir(parents=True, exist_ok=True)
    drafter = getattr(cop.drafter, "name", "custom")
    tag = f"{Path(set_name).stem}_{drafter}_{today().isoformat()}" + ("_partial" if only else "")

    rows, passed, spent = [], 0, 0.0
    for case in cases:
        if max_usd is not None and spent_before + spent >= max_usd:
            raise BudgetExceeded(f"stopped before {case['id']}: ${spent_before + spent:.4f} spent, cap ${max_usd}")
        history = [{"customer": t, "agent": None} for t in case.get("turns", [])]
        r = cop.ask(case["q"], history=history)
        ok, problems = check(case, r)
        passed += ok
        u = r.usage or {}
        spent += u.get("cost_usd") or 0.0
        rows.append({
            "id": case["id"], "question": case["q"], "expected": case["decision"].upper(),
            "got": r.decision, "decided_by": r.decision_by, "turns": len(history), "queue": r.queue, "reply": r.reply,
            "cited": " ".join(f["id"] for f in r.cited_facts), "validator": r.status,
            "validator_errors": " | ".join(r.validator_errors), "router": " ".join(r.router_rules),
            "latency_ms": r.latency_ms, "model_calls": u.get("calls", 0), "input_tokens": u.get("input", 0),
            "output_tokens": u.get("output", 0), "cache_read_tokens": u.get("cache_read", 0),
            "cost_usd": round(u.get("cost_usd") or 0.0, 6),
            "auto_check": "PASS" if ok else "FAIL: " + "; ".join(problems), "correct_human": "",
            "tests": case["why"],
        })
        if not quiet:
            print(f"{case['id']} {'PASS' if ok else 'FAIL'}  {case['q'][:60]}" + ("" if ok else f"  -> {problems}"))

    with (out / f"eval_{tag}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)

    conf = {(e, g): 0 for e in LABELS for g in LABELS}
    for x in rows:
        conf[(x["expected"], x["got"])] += 1
    dec_ok = sum(conf[(lab, lab)] for lab in LABELS)
    by: dict[str, int] = {}
    for x in rows:
        by[x["decided_by"]] = by.get(x["decided_by"], 0) + 1
    model_lat = [x["latency_ms"] for x in rows if x["model_calls"]]
    caught = sum(x["validator"] in ("approved_after_retry", "blocked_fallback") for x in rows)
    summary = {
        "set": Path(set_name).stem, "frozen": set_name in FROZEN, "drafter": drafter, "as_of": today().isoformat(),
        "cases": len(rows), "passed": passed, "decision_ok": dec_ok,
        "decided_by": by, "validator_caught": caught,
        "model_calls": sum(x["model_calls"] for x in rows), "cost_usd": round(spent, 4),
        "latency_ms_p50": pct(model_lat, 0.5), "latency_ms_p95": pct(model_lat, 0.95),
        "confusion": {f"{e}->{g}": n for (e, g), n in conf.items() if n},
        "failed": [x["id"] for x in rows if x["auto_check"] != "PASS"], "partial": bool(only),
    }
    (out / f"eval_{tag}.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    md = [f"# Eval: {Path(set_name).stem}, {drafter} drafter, as of {today().isoformat()}", ""]
    if set_name in FROZEN:
        md += ["**Frozen set**: written before the system was run on it; no rule was tuned on these cases.", ""]
    md += [f"Automatic checks passed: **{passed}/{len(rows)}**. Decision accuracy: **{dec_ok}/{len(rows)}**. "
           "Human review column is filled in by hand.", "",
           "Who made the final decision: " + ", ".join(f"{k} {v}" for k, v in sorted(by.items()))
           + " (rules = deterministic engine, model = Claude changed it, validator = blocked twice).", "",
           f"Validator caught and fixed/blocked: {caught}. Model calls: {summary['model_calls']}. "
           f"Cost: ${summary['cost_usd']:.4f}. Latency of cases that called the model: "
           f"p50 {summary['latency_ms_p50']} ms, p95 {summary['latency_ms_p95']} ms.", "",
           "## Decision confusion matrix (rows = expected, columns = what the copilot chose)", "",
           "| expected \\ got | " + " | ".join(LABELS) + " |", "|---|" + "---|" * len(LABELS)]
    md += [f"| **{e}** | " + " | ".join(str(conf[(e, g)]) for g in LABELS) + " |" for e in LABELS]
    md += ["", "Per decision: " + ", ".join(
        f"{lab} precision {conf[(lab, lab)]}/{sum(conf[(e, lab)] for e in LABELS)} "
        f"recall {conf[(lab, lab)]}/{sum(conf[(lab, g)] for g in LABELS)}" for lab in LABELS), "",
           "| # | Question | Expected | Got | By | Queue | Validator | Cited | ms | $ | Auto check | Correct? (human) |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for x in rows:
        q = (f"({x['turns']} earlier msgs) " if x["turns"] else "") + x["question"]
        md.append(f"| {x['id']} | {q} | {x['expected']} | {x['got']} | {x['decided_by']} | {x['queue']} | "
                  f"{x['validator']} | {x['cited']} | {x['latency_ms']} | {x['cost_usd']:.4f} | {x['auto_check']} | |")
    md += ["", "## Replies", ""]
    for x in rows:
        md += [f"**{x['id']}. {x['question']}**", "", f"> {x['reply']}", ""]
        if x["validator_errors"]:
            md += [f"_Validator caught:_ {x['validator_errors']}", ""]
    (out / f"eval_{tag}.md").write_text("\n".join(md), encoding="utf-8")
    summary["report"] = str(out / f"eval_{tag}.md")
    if not quiet:
        print("\nconfusion (expected -> got): " + (", ".join(f"{e}->{g}:{n}" for (e, g), n in conf.items() if n and e != g)
                                                  or "no confusions"))
        print("decided by: " + ", ".join(f"{k} {v}" for k, v in sorted(by.items())))
        print(f"{passed}/{len(rows)} passed automatic checks, decision accuracy {dec_ok}/{len(rows)}, "
              f"cost ${spent:.4f} -> {summary['report']}")
    return summary


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--baseline", action="store_true", help="offline baseline drafter, no API calls")
    ap.add_argument("--model", default=None, help="claude-sonnet-5-5 or claude-haiku-5-5 (default: COPILOT_MODEL)")
    ap.add_argument("--out", default=str(HERE / "results"))
    ap.add_argument("--set", default="questions.yml",
                    help="questions.yml, questions_tr.yml, conversations.yml, holdout.yml or attacks.yml")
    ap.add_argument("--only", default="", help="comma-separated case ids to run (e.g. from scripts/policy_impact.py)")
    ap.add_argument("--max-usd", type=float, default=None, help="stop before going over this API spend")
    args = ap.parse_args()
    run(args.set, make_copilot(args.baseline, args.model), Path(args.out), args.only, args.max_usd)


if __name__ == "__main__":
    main()
