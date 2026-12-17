"""Policy drift check: has any source page changed since I wrote the facts?

python scripts/check_policy_drift.py            # compare with saved fingerprints
python scripts/check_policy_drift.py --update   # save current fingerprints (after re-checking the facts)

It stores only a hash + date per page (kb/snapshots/), never the page text, and fetches each page once,
politely. Changed page -> list the facts that cite it, so a human re-reads them before the next test day.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import time
import urllib.request
from datetime import date
from html.parser import HTMLParser
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from copilot.kb import load_facts  # noqa: E402

SNAP = Path(__file__).resolve().parent.parent / "kb" / "snapshots" / "fingerprints.json"


class TextOnly(HTMLParser):
    def __init__(self):
        super().__init__()
        self.skip, self.parts = 0, []

    def handle_starttag(self, tag, attrs):
        if tag in ("script", "style", "noscript", "header", "footer", "nav", "svg"):
            self.skip += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "noscript", "header", "footer", "nav", "svg") and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if not self.skip:
            self.parts.append(data)


def fingerprint(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "policy-drift-check (personal research prototype)"})
    html = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    p = TextOnly()
    p.feed(html)
    text = re.sub(r"\s+", " ", " ".join(p.parts))
    # ignore the rotating review carousel, which changes on every load
    text = re.split(r"Love Stories with Brilliance", text)[0]
    return hashlib.sha256(text.encode()).hexdigest()[:16]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--update", action="store_true")
    args = ap.parse_args()
    facts = load_facts()
    by_url: dict[str, list[str]] = {}
    for f in facts:
        by_url.setdefault(f.source, []).append(f.id)
    old = json.loads(SNAP.read_text()) if SNAP.exists() else {}
    new, changed = {}, []
    for url, ids in sorted(by_url.items()):
        try:
            fp = fingerprint(url)
        except Exception as exc:
            print(f"!! {url}: {exc}")
            continue
        new[url] = {"hash": fp, "checked": date.today().isoformat()}
        if url in old and old[url]["hash"] != fp:
            changed.append((url, ids))
        time.sleep(1.5)
    for url, ids in changed:
        print(f"CHANGED {url} -> re-read facts {', '.join(ids)}")
    if not changed:
        print("no changes detected" if old else "no previous fingerprints; run with --update to save them")
    if args.update:
        SNAP.parent.mkdir(parents=True, exist_ok=True)
        SNAP.write_text(json.dumps(new, indent=2))
        print(f"saved {len(new)} fingerprints")


if __name__ == "__main__":
    main()
