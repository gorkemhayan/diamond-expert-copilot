"""Policy change impact: which test cases depend on a policy that changed (or is about to expire)?

python scripts/policy_impact.py --facts R-02,S-01          # facts you know changed
python scripts/policy_impact.py --drift                    # take them from check_policy_drift.py (fetches pages)
python scripts/policy_impact.py --expiring 30              # seasonal facts whose valid_until is within 30 days
add --rerun to run only the affected cases with the offline baseline (or Claude if ANTHROPIC_API_KEY is set)

Output: changed facts -> affected eval cases (by set), plus the exact command to re-run just those.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from copilot.kb import load_facts, today  # noqa: E402

SETS = ("questions.yml", "questions_tr.yml", "conversations.yml", "holdout.yml", "attacks.yml", "holdout_v2.yml", "attacks_v2.yml", "holdout_v3.yml")


def case_facts(case: dict) -> set[str]:
    ids: set[str] = set()
    for key in ("must_cite", "conditional_cite"):
        for group in case.get(key, []) or []:
            ids |= set(group)
    ids |= set(case.get("must_not_cite", []) or [])
    return ids


def affected(fact_ids: set[str]) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for name in SETS:
        p = ROOT / "eval" / name
        if not p.exists():
            continue
        for c in yaml.safe_load(p.read_text(encoding="utf-8")) or []:
            hit = case_facts(c) & fact_ids
            if hit:
                out.setdefault(name, []).append({"id": c["id"], "q": c["q"], "facts": sorted(hit)})
    return out


def from_drift() -> set[str]:
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_policy_drift.py")], capture_output=True, text=True)
    ids: set[str] = set()
    for line in r.stdout.splitlines():
        if line.startswith("CHANGED") and "re-read facts" in line:
            ids |= {x.strip() for x in line.split("re-read facts", 1)[1].split(",")}
    print(r.stdout.strip())
    return ids


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--facts", default="")
    ap.add_argument("--drift", action="store_true")
    ap.add_argument("--expiring", type=int, default=None, help="days ahead")
    ap.add_argument("--rerun", action="store_true")
    a = ap.parse_args()

    ids = {x.strip() for x in a.facts.split(",") if x.strip()}
    if a.drift:
        ids |= from_drift()
    if a.expiring is not None:
        limit = today() + timedelta(days=a.expiring)
        for f in load_facts():
            if f.valid_until and today().isoformat() <= f.valid_until <= limit.isoformat():
                print(f"EXPIRING {f.id} on {f.valid_until}")
                ids.add(f.id)
    if not ids:
        print("No changed or expiring facts. Nothing to re-test.")
        return
    hits = affected(ids)
    print(f"\nChanged facts: {', '.join(sorted(ids))}")
    if not hits:
        print("No test case depends on them. Add one: an untested policy is a blind spot.")
        return
    for name, cases in hits.items():
        print(f"\n{name}:")
        for c in cases:
            print(f"  {c['id']:4} [{', '.join(c['facts'])}]  {c['q']}")
        cmd = [sys.executable, "-m", "eval.run_eval", "--set", name, "--only", ",".join(c["id"] for c in cases)]
        print("  re-run: " + " ".join(cmd[1:]))
        if a.rerun:
            subprocess.run(cmd, cwd=ROOT)


if __name__ == "__main__":
    main()
