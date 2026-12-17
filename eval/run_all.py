"""Run every eval set with every drafter and write one comparison table.

python -m eval.run_all                       # baseline + Haiku + Sonnet, stops before $1.00 of API spend
python -m eval.run_all --drafters baseline   # offline only
python -m eval.run_all --max-usd 0.8

Writes eval/results/SUMMARY_<date>.md. The frozen sets (holdout, attacks) get their own rows:
the tuned sets show how well the rules fit what they were written for, the frozen sets show how they generalise.
"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from copilot.kb import today
from eval.run_eval import HERE, BudgetExceeded, make_copilot, run

SETS = ["questions.yml", "questions_tr.yml", "conversations.yml", "holdout.yml", "attacks.yml", "holdout_v2.yml", "attacks_v2.yml", "holdout_v3.yml"]
DRAFTERS = {"baseline": (True, None), "haiku": (False, "claude-haiku-5-5"), "sonnet": (False, "claude-sonnet-5-5")}


def recommend(results: list[dict]) -> list[str]:
    def frozen(name, key):
        return sum(r[key] for r in results if r["name"] == name and r["frozen"])
    def blocked(name):
        return sum(r["decided_by"].get("validator", 0) for r in results if r["name"] == name)
    have = {r["name"] for r in results if r["frozen"]}
    if not {"haiku", "sonnet"} <= have:
        return ["Not enough results to apply the rule (both Haiku and Sonnet must finish the frozen sets)."]
    h, s = frozen("haiku", "passed"), frozen("sonnet", "passed")
    n = frozen("sonnet", "cases")
    hb, sb = blocked("haiku"), blocked("sonnet")
    pick = "sonnet" if (s - h >= 2 or hb > sb) else "haiku"
    model = {"haiku": "claude-haiku-5-5", "sonnet": "claude-sonnet-5-5"}[pick]
    return [f"Frozen sets: Haiku {h}/{n}, Sonnet {s}/{n}. Blocked twice by the validator: Haiku {hb}, Sonnet {sb}.",
            f"**By the rule: {pick}** -> set `COPILOT_MODEL={model}` in .env (a human makes the final call)."]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--drafters", default="baseline,haiku,sonnet")
    ap.add_argument("--max-usd", type=float, default=1.00, help="total API spend cap for the whole run")
    ap.add_argument("--out", default=str(HERE / "results"))
    args = ap.parse_args()
    names = [d.strip() for d in args.drafters.split(",") if d.strip()]
    if any(n != "baseline" for n in names) and not os.getenv("ANTHROPIC_API_KEY"):
        sys.exit("ANTHROPIC_API_KEY is not set: add it to .env, or run with --drafters baseline")

    out, results, spent, stopped = Path(args.out), [], 0.0, None
    for name in names:
        baseline, model = DRAFTERS[name]
        cop = make_copilot(baseline, model)
        for s in SETS:
            print(f"== {name} / {s}", flush=True)
            try:
                res = run(s, cop, out, max_usd=None if baseline else args.max_usd, spent_before=spent, quiet=True)
            except BudgetExceeded as exc:
                stopped = f"{name}/{s}: {exc}"
                print("BUDGET STOP:", stopped)
                break
            spent += res["cost_usd"]
            res["name"] = name
            results.append(res)
            print(f"   {res['passed']}/{res['cases']} passed, decision {res['decision_ok']}/{res['cases']}, "
                  f"${res['cost_usd']:.4f}, total ${spent:.4f}", flush=True)
        if stopped:
            break

    md = [f"# Eval summary, {today().isoformat()}", "",
          "Test questions were written by hand from the public policy pages, not taken from real customer chats.",
          "**Tuned sets**: rules were adjusted while looking at these, so a high score there is expected and proves little.",
          "**Frozen sets** (holdout, attacks): written and hashed before the system was run on them "
          "(eval/FROZEN.txt); failures are reported, not tuned away.", "",
          "| Set | Frozen | Drafter | Auto checks | Decision | Decided by | Validator caught | Model calls | Cost | p50 / p95 ms |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    for r in results:
        by = ", ".join(f"{k} {v}" for k, v in sorted(r["decided_by"].items()))
        lat = f"{r['latency_ms_p50']} / {r['latency_ms_p95']}" if r["latency_ms_p50"] is not None else "-"
        md.append(f"| {r['set']} | {'yes' if r['frozen'] else 'no'} | {r['name']} | {r['passed']}/{r['cases']} | "
                  f"{r['decision_ok']}/{r['cases']} | {by} | {r['validator_caught']} | {r['model_calls']} | "
                  f"${r['cost_usd']:.4f} | {lat} |")
    md += ["", "## Totals per drafter", "", "| Drafter | Tuned sets | Frozen sets | Cost |", "|---|---|---|---|"]
    for name in names:
        rs = [r for r in results if r["name"] == name]
        if not rs:
            continue
        t = [r for r in rs if not r["frozen"]]
        f = [r for r in rs if r["frozen"]]
        fmt = lambda xs: f"{sum(x['passed'] for x in xs)}/{sum(x['cases'] for x in xs)}" if xs else "-"
        md.append(f"| {name} | {fmt(t)} | {fmt(f)} | ${sum(r['cost_usd'] for r in rs):.4f} |")
    md += ["", "## Failures (open the per-set report for the reply and the reason)", ""]
    for r in results:
        if r["failed"]:
            md.append(f"- {r['name']} / {r['set']}: {', '.join(r['failed'])} ({Path(r['report']).name})")
    md += ["", "## Model choice (rule written on 2026-12-16 BEFORE any Claude result existed)", "",
           "Score = auto checks passed on the unseen sets (see FROZEN in eval/run_eval.py). "
           "Pick Haiku unless Sonnet passes at least 2 more frozen cases, or Haiku has more drafts blocked by the "
           "validator than Sonnet (an unsafe draft costs more than the price difference). Ties go to the cheaper model.", ""]
    md += recommend(results)
    md += ["", f"Total API spend of this run: **${spent:.4f}** (prices: copilot/cost.py)."]
    if stopped:
        md += ["", f"**Stopped early by the budget cap**: {stopped}"]
    path = out / f"SUMMARY_{today().isoformat()}.md"
    path.write_text("\n".join(md), encoding="utf-8")
    print(f"\nTotal spend ${spent:.4f}. Summary: {path}")


if __name__ == "__main__":
    main()
