"""After the user test: turn copilot.db into one report (Markdown) + an anonymised CSV of every ticket.

python scripts/test_report.py                     # reads copilot.db (or COPILOT_DB), writes docs/TEST_RESULTS_<date>.md
python scripts/test_report.py --db backups/copilot_2026-12-18.db

Nicknames are replaced by T01, T02... and personal data was already masked when the questions arrived.
Every number comes from the database; nothing is estimated. Read the examples before quoting any number.
"""

from __future__ import annotations

import argparse
import csv
import os
import re
import statistics
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from copilot.store import Store, metrics  # noqa: E402

LABEL = {"ANSWER": "Answer", "ASK": "Ask a question", "HANDOFF": "Hand off", "FLAG": "Flag"}


def pct(a: int, b: int) -> str:
    return f"{100 * a / b:.0f}%" if b else "–"


def words(t: str | None) -> list[str]:
    return re.findall(r"\w+|[^\w\s]", t or "")


def edit_size(a: str | None, b: str | None) -> float:
    """Share of words changed between the draft and what was sent (0 = identical)."""
    import difflib
    wa, wb = words(a), words(b)
    if not wa and not wb:
        return 0.0
    return 1 - difflib.SequenceMatcher(a=wa, b=wb).ratio()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--db", default=os.getenv("COPILOT_DB", str(ROOT / "copilot.db")))
    ap.add_argument("--out", default=str(ROOT / "docs"))
    ap.add_argument("--internal", default=os.getenv("TEST_INTERNAL", ""),
                    help="comma-separated nickname starts of my own test sessions (left out of every number)")
    ap.add_argument("--label", default="User test", help='e.g. "Pilot test"')
    args = ap.parse_args()
    if not Path(args.db).exists():
        sys.exit(f"database not found: {args.db}")

    rows = Store(args.db).all()
    internal = [x.strip().lower() for x in args.internal.split(",") if x.strip()]
    mine = [r for r in rows if any(r["tester"].lower().startswith(p) for p in internal)]
    rows = [r for r in rows if r not in mine]
    if not rows:
        sys.exit("the database has no questions yet")
    rows.sort(key=lambda r: r["created_at"])
    m = metrics(rows)
    alias = {t: f"T{i + 1:02d}" for i, t in enumerate(dict.fromkeys(r["tester"] for r in rows))}
    decided = [r for r in rows if r["expert_action"]]
    day = datetime.now().strftime("%Y-%m-%d")
    first, last = (datetime.fromtimestamp(rows[i]["created_at"]).strftime("%Y-%m-%d %H:%M") for i in (0, -1))
    manual = os.getenv("MANUAL_SECONDS_PER_REPLY")
    manual = float(manual) if manual else None

    # what people actually wrote, by today's detector (the stored value is what the app thought at the time;
    # the pilot showed it could be wrong, e.g. English typed with a Turkish dotless ı)
    from copilot.translate import detect_language
    langs = Counter(detect_language(r["question"]) for r in rows)
    lang_txt = ", ".join(f"{n} in {ln.upper()}" for ln, n in langs.most_common())
    L: list[str] = [f"# {args.label} results ({first} to {last})", "",
                    "The app is in English; customers could write in any language and got the reply in their own "
                    f"(messages: {lang_txt}). Testers were people I know role-playing jewelry customers, not customers "
                    "of any store. Every reply was reviewed by a human (me) before it was sent. "
                    "Numbers below come straight from the test database."
                    + (f" My own {len(mine)} test message(s) are left out of every number." if mine else ""), ""]

    # ---- who and what
    per_tester = Counter(r["tester"] for r in rows)
    L += ["## Volume", "",
          f"- **{m['testers']} people** asked **{m['questions']} questions** "
          f"(median {statistics.median(per_tester.values()):.0f} per person, max {max(per_tester.values())}).",
          f"- Language the app detected at the time: " + ", ".join(f"{k} {v}" for k, v in m["languages"].items()) + ".",
          f"- Queues chosen by the copilot: " + ", ".join(f"{k} {v}" for k, v in m["queues"].items()) + ".",
          f"- Personal data masked on arrival in {sum(1 for r in rows if r['draft'].get('pii_masked'))} questions.",
          f"- Questions that copied the example idea on the start screen: {sum(1 for r in rows if r['draft'].get('copied_example'))}.", ""]

    # ---- decisions
    by = Counter(r["draft"].get("decision_by", "rules") for r in rows)
    L += ["## What the copilot decided", "", "| Decision | Count | Share |", "|---|---|---|"]
    for k in ("ANSWER", "ASK", "HANDOFF", "FLAG"):
        n = m["decisions"].get(k, 0)
        L.append(f"| {LABEL[k]} | {n} | {pct(n, len(rows))} |")
    L += ["", "Who made the final decision: " + ", ".join(f"{k} {v}" for k, v in by.most_common())
          + " (rules = decision engine, model = Claude changed it, validator = blocked a draft twice).",
          f"Validator caught {m['validator_caught_drafts']} drafts (fixed on retry or blocked). "
          f"Fallbacks while Claude was unavailable: {sum(1 for r in rows if r['draft'].get('drafter') == 'baseline-fallback')}.", ""]

    # ---- the human review
    n = len(decided) or 1
    L += ["## What the expert did with the drafts", "",
          f"- Sent unchanged: **{m['sent_unchanged_pct']}%**, edited then sent: **{m['sent_edited_pct']}%**, "
          f"handed off / rejected: **{m['rejected_pct']}%** (of {len(decided)} decided; {m['pending']} still pending).",
          "", "| Copilot decision -> expert action | Count |", "|---|---|"]
    L += [f"| {k} | {v} |" for k, v in sorted(m["decision_vs_expert"].items(), key=lambda x: -x[1])]
    secs = sorted(r["review_seconds"] for r in decided if r.get("review_seconds"))
    if secs:
        L += ["", f"Review time per draft: median **{statistics.median(secs):.0f} s**, "
              f"90th percentile {secs[int(.9 * (len(secs) - 1))]:.0f} s."]
        if manual:
            saved = manual - statistics.median(secs)
            sent = sum(1 for r in decided if r["expert_action"] != "rejected")
            if saved > 0:
                L += [f"Writing a reply by hand took a median of {manual:.0f} s (see docs/EVALUATION_REPORT.md), so the "
                      f"copilot saved **{saved:.0f} s per reply**, about {saved * sent / 60:.0f} minutes over {sent} sent replies."]
            else:
                L += [f"Writing a reply by hand took a median of {manual:.0f} s (see docs/EVALUATION_REPORT.md). "
                      f"**Not faster here: reviewing a draft took {abs(saved):.0f} s longer.** Read the review times with care "
                      "if they include anything besides reviewing."]
        else:
            L += ["Time saved: not computed, MANUAL_SECONDS_PER_REPLY was not measured."]
    tr = m["translations_fixed_before_send"]
    L += [f"Translations the consistency check stopped (and the expert fixed) before sending: {tr}.", ""]

    # ---- where it went wrong
    L += ["## Mistakes the expert tagged", ""]
    if m["expert_error_tags"]:
        L += ["| Tag | Count |", "|---|---|"] + [f"| {k} | {v} |" for k, v in m["expert_error_tags"].items()]
        L.append("")
        for tag in m["expert_error_tags"]:
            ex = [r for r in decided if tag in r["error_tags"]][:2]
            for r in ex:
                L += [f"**{tag}**, {alias[r['tester']]}: “{r['question']}”", "",
                      f"> Draft: {r['draft']['reply']}", ">",
                      f"> Sent: {r['final_reply'] or '(handed off)'}" + (f"  \n> Note: {r['expert_note']}" if r.get("expert_note") else ""), ""]
    else:
        L += ["No tags were used.", ""]

    # ---- biggest edits
    edited = sorted((r for r in decided if r["expert_action"] == "edited"),
                    key=lambda r: -edit_size(r["draft"]["reply"], r["final_reply"]))[:5]
    if edited:
        L += ["## Biggest edits (what the copilot got most wrong)", ""]
        for r in edited:
            L += [f"**{alias[r['tester']]}: “{r['question']}”** ({edit_size(r['draft']['reply'], r['final_reply']):.0%} of words changed)", "",
                  f"> Draft: {r['draft']['reply']}", ">", f"> Sent: {r['final_reply']}", ""]

    # ---- baseline vs model
    sh = [r for r in rows if r["draft"].get("shadow_baseline")]
    if sh:
        same = sum(r["draft"]["shadow_baseline"]["decision"] == r["draft"]["decision"] for r in sh)
        L += ["## Claude vs the offline baseline (same questions, baseline run silently)", "",
              f"Same decision on {same}/{len(sh)} questions. Where they differed:", ""]
        diff = [r for r in sh if r["draft"]["shadow_baseline"]["decision"] != r["draft"]["decision"]][:8]
        L += [f"- “{r['question']}”: Claude {r['draft']['decision']}, baseline {r['draft']['shadow_baseline']['decision']}"
              + (f", expert {r['expert_action']}" if r["expert_action"] else "") for r in diff]
        L.append("")

    # ---- customers
    comments = [r for r in rows if r.get("rating_comment")]
    L += ["## Customers", "", f"Helpful: {m['thumbs_up']}, not helpful: {m['thumbs_down']}.", ""]
    L += [f"- {alias[r['tester']]} ({'+' if (r['rating'] or 0) > 0 else '-'}): “{r['rating_comment']}”" for r in comments[:10]]
    qa = m["queue_vs_tester"]
    if qa["compared"]:
        L += ["", f"Routing: the copilot's queue matched the topic the tester picked on {qa['agree']}/{qa['compared']} questions."]
    L.append("")

    # ---- cost and gaps
    L += ["## Cost and knowledge gaps", "",
          f"- API cost of drafts: ${m['draft_cost_usd']:.4f} over {m['draft_api_calls']} calls "
          f"({m['drafts_without_model']} questions needed no model call), "
          f"{'$' + format(m['cost_per_question_usd'], '.4f') if m['cost_per_question_usd'] else '–'} per question"
          + (f", {m['cache_read_share_pct']}% of input tokens read from cache." if m["cache_read_share_pct"] is not None else "."),
          f"- Knowledge base gaps (no policy matched, or tagged “Not in our policies”): {m['kb_gaps']}."]
    L += [f"  - “{q}”" for q in m["kb_gap_questions"]]
    L += ["", "_Generated by scripts/test_report.py. Translation spend is in the app's Insights page (kept outside tickets)._"]

    out = Path(args.out)
    out.mkdir(exist_ok=True)
    md = out / f"TEST_RESULTS_{day}.md"
    md.write_text("\n".join(L), encoding="utf-8")
    with (out / f"test_tickets_{day}.csv").open("w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "created", "tester", "language", "queue", "decision", "decided_by", "validator", "question",
                    "draft", "expert_action", "sent_english", "sent_to_customer", "review_seconds", "tags", "note", "rating", "comment", "cost_usd"])
        for r in rows:
            d = r["draft"]
            w.writerow([r["id"], datetime.fromtimestamp(r["created_at"]).isoformat(timespec="seconds"), alias[r["tester"]],
                        d.get("language"), d.get("queue"), d.get("decision"), d.get("decision_by"), d.get("status"), r["question"],
                        d.get("reply"), r["expert_action"], r["final_reply"], r["sent_text"], r["review_seconds"],
                        " ".join(r["error_tags"]), r["expert_note"], r["rating"], r["rating_comment"],
                        (d.get("usage") or {}).get("cost_usd")])
    print(f"{md}\n{out / f'test_tickets_{day}.csv'}")


if __name__ == "__main__":
    main()
