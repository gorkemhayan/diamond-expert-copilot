"""SQLite log of every question, draft, expert decision and customer rating."""

from __future__ import annotations

import json
import sqlite3
import threading
import time
import hashlib
import hmac
import secrets
import uuid
from pathlib import Path
from typing import Any

from .validator import category

SCHEMA = """
CREATE TABLE IF NOT EXISTS tickets (
    id TEXT PRIMARY KEY,
    created_at REAL NOT NULL,
    tester TEXT NOT NULL,
    tester_queue TEXT,                 -- what the tester picked: expert (before purchase) | care (existing order)
    question TEXT NOT NULL,
    draft_json TEXT NOT NULL,          -- full pipeline Result
    state TEXT NOT NULL,               -- pending | sent | handed_off
    expert_action TEXT,                -- approved | edited | rejected
    final_reply TEXT,                  -- approved ENGLISH text (single source of truth)
    customer_lang TEXT,
    sent_text TEXT,                    -- what the customer actually received (translated + checked)
    translation_errors TEXT,           -- json list of consistency problems found (before a fix)
    review_seconds REAL,               -- how long the expert spent on this draft
    expert_note TEXT,                  -- why it was edited/rejected
    error_tags TEXT,                   -- json list, e.g. ["missed_by_validator", "wrong_fact"]
    decided_at REAL,
    rating INTEGER,                    -- +1 / -1 from the customer
    rating_comment TEXT
);
CREATE INDEX IF NOT EXISTS idx_state ON tickets(state, created_at);
CREATE TABLE IF NOT EXISTS meta (k TEXT PRIMARY KEY, v TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS sessions (
    token_hash TEXT PRIMARY KEY,       -- sha256 of the secret the browser holds; the secret itself is never stored
    tester TEXT NOT NULL UNIQUE,       -- nickname + random suffix, e.g. "deniz-3f2a"
    created_at REAL NOT NULL,
    ip_hash TEXT                       -- HMAC of the client IP with a per-install secret; never the IP itself
);
"""

def _serialised(fn):
    """One writer at a time (see Store)."""
    def wrapper(self, *a, **k):
        with self._write:
            return fn(self, *a, **k)
    wrapper.__name__, wrapper.__doc__ = fn.__name__, fn.__doc__
    return wrapper


def _h(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


ERROR_TAGS = [
    "missed_by_validator",   # the validator approved it but it was wrong: the most valuable finding
    "wrong_fact", "missing_condition", "tone", "too_long", "should_handoff", "unnecessary_handoff",
    "retrieval_miss", "language",
    "kb_gap",                # the answer isn't in the knowledge base at all: feeds the gap report
]


class Store:
    """SQLite store. FastAPI runs sync endpoints on a thread pool, so every thread gets its OWN connection
    (one shared connection broke under a 50-user load test: "cannot commit - no transaction is active").
    WAL lets readers run while one writer writes; writes are also serialised by a lock so read-modify-write
    updates (spend totals) can't lose an update."""

    def __init__(self, path: str | Path = "copilot.db"):
        self.path = str(path)
        self._local = threading.local()
        self._write = threading.RLock()
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.executescript(SCHEMA)
        row = self.conn.execute("SELECT v FROM meta WHERE k='ip_secret'").fetchone()
        if row is None:
            self.conn.execute("INSERT INTO meta VALUES ('ip_secret', ?)", (secrets.token_hex(32),))
            self.conn.commit()
            row = self.conn.execute("SELECT v FROM meta WHERE k='ip_secret'").fetchone()
        self._ip_key = row[0].encode()

    @property
    def conn(self) -> sqlite3.Connection:
        c = getattr(self._local, "conn", None)
        if c is None:
            c = sqlite3.connect(self.path, timeout=15)
            c.row_factory = sqlite3.Row
            c.execute("PRAGMA busy_timeout=15000")
            self._local.conn = c
        return c

    @_serialised
    def add_spend(self, kind: str, usage: dict[str, Any] | None) -> None:
        """Running totals of API spend that isn't tied to one draft (e.g. translations, also failed ones)."""
        if not usage or not usage.get("calls"):
            return
        tokens = sum(usage.get(k, 0) for k in ("input", "output", "cache_read", "cache_write"))
        for key, val in ((f"spend_{kind}_usd", usage.get("cost_usd") or 0.0), (f"spend_{kind}_calls", usage["calls"]),
                         (f"spend_{kind}_tokens", tokens)):
            row = self.conn.execute("SELECT v FROM meta WHERE k=?", (key,)).fetchone()
            new = float(row[0]) + float(val) if row else float(val)
            self.conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, repr(new)))
        self.conn.commit()

    def spend(self, kind: str) -> tuple[float, int]:
        get = lambda k: self.conn.execute("SELECT v FROM meta WHERE k=?", (k,)).fetchone()
        usd, calls = get(f"spend_{kind}_usd"), get(f"spend_{kind}_calls")
        return (float(usd[0]) if usd else 0.0, int(float(calls[0])) if calls else 0)

    def spend_tokens(self, kind: str) -> int:
        row = self.conn.execute("SELECT v FROM meta WHERE k=?", (f"spend_{kind}_tokens",)).fetchone()
        return int(float(row[0])) if row else 0

    def _ip(self, ip: str) -> str:
        return hmac.new(self._ip_key, ip.encode(), hashlib.sha256).hexdigest()

    def sessions_for_ip(self, ip: str) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM sessions WHERE ip_hash=?", (self._ip(ip),)).fetchone()[0]

    def total_questions(self) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]

    @_serialised
    def new_session(self, nickname: str, ip: str = "") -> tuple[str, str]:
        """Return (secret token for the browser, tester id). Same nickname twice = two different testers."""
        token = secrets.token_urlsafe(24)
        tester = f"{nickname}-{secrets.token_hex(2)}"
        self.conn.execute("INSERT INTO sessions VALUES (?,?,?,?)", (_h(token), tester, time.time(), self._ip(ip)))
        self.conn.commit()
        return token, tester

    def tester_for(self, token: str | None) -> str | None:
        if not token:
            return None
        row = self.conn.execute("SELECT tester FROM sessions WHERE token_hash=?", (_h(token),)).fetchone()
        return row[0] if row else None

    @_serialised
    def create(self, tester: str, question: str, result: dict[str, Any], tester_queue: str | None = None) -> str:
        tid = uuid.uuid4().hex[:10]
        self.conn.execute(
            "INSERT INTO tickets (id, created_at, tester, tester_queue, question, draft_json, state) "
            "VALUES (?,?,?,?,?,?, 'pending')",
            (tid, time.time(), tester, tester_queue, question, json.dumps(result)),
        )
        self.conn.commit()
        return tid

    def get(self, tid: str) -> dict[str, Any] | None:
        r = self.conn.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
        return self._row(r) if r else None

    @_serialised
    def decide(self, tid: str, action: str, final_reply: str | None, note: str | None, tags: list[str],
               customer_lang: str = "en", sent_text: str | None = None, translation_errors: list[str] | None = None,
               review_seconds: float | None = None) -> None:
        if action not in {"approved", "edited", "rejected"}:
            raise ValueError("bad action")
        bad = [t for t in tags if t not in ERROR_TAGS]
        if bad:
            raise ValueError(f"unknown tags {bad}")
        state = "handed_off" if action == "rejected" else "sent"
        self.conn.execute(
            "UPDATE tickets SET state=?, expert_action=?, final_reply=?, customer_lang=?, sent_text=?, "
            "translation_errors=?, review_seconds=?, expert_note=?, error_tags=?, decided_at=? "
            "WHERE id=? AND state='pending'",
            (state, action, final_reply, customer_lang, sent_text, json.dumps(translation_errors or []),
             review_seconds, note, json.dumps(tags), time.time(), tid),
        )
        self.conn.commit()

    @_serialised
    def rate(self, tid: str, tester: str, rating: int, comment: str | None) -> None:
        self.conn.execute("UPDATE tickets SET rating=?, rating_comment=? WHERE id=? AND tester=?",
                          (1 if rating > 0 else -1, (comment or "")[:500], tid, tester))
        self.conn.commit()

    def history(self, tester: str, before: float | None = None) -> list[dict[str, Any]]:
        """Earlier turns of this tester's conversation, oldest first, in the shape Copilot.ask() expects:
        the customer's question and what the expert actually sent back (None while still pending)."""
        sql, args = "SELECT question, sent_text FROM tickets WHERE tester=?", [tester]
        if before is not None:
            sql, args = sql + " AND created_at < ?", args + [before]
        rows = self.conn.execute(sql + " ORDER BY created_at", args).fetchall()
        return [{"customer": r[0], "agent": r[1]} for r in rows]

    def pending(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM tickets WHERE state='pending' ORDER BY created_at").fetchall()
        out = []
        for r in rows:
            d = self._row(r)
            d["thread"] = self.history(d["tester"], before=d["created_at"])   # what came before, for the expert
            out.append(d)
        return out

    def for_tester(self, tester: str) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM tickets WHERE tester=? ORDER BY created_at", (tester,)).fetchall()
        out = []
        for r in rows:
            d = self._row(r)
            # customers never see drafts, only what the expert sent
            out.append({"id": d["id"], "question": d["question"], "state": d["state"], "reply": d["sent_text"],
                        "rating": d["rating"], "created_at": d["created_at"], "lang": d["draft"].get("language", "en"),
                        "tester_queue": d.get("tester_queue")})
        return out

    def recent_decided(self, limit: int = 10) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM tickets WHERE state != 'pending' ORDER BY decided_at DESC LIMIT ?",
                                 (limit,)).fetchall()
        out = []
        for r in rows:
            d = self._row(r)
            out.append({"id": d["id"], "question": d["question"], "question_en": d["draft"].get("question_en"),
                        "language": d["customer_lang"], "queue": d["draft"].get("queue"), "action": d["expert_action"], "english": d["final_reply"],
                        "sent": d["sent_text"], "translation_errors": d["translation_errors"],
                        "draft": d["draft"].get("reply"), "decision": d["draft"].get("decision")})
        return out

    def count_for_tester(self, tester: str) -> int:
        return self.conn.execute("SELECT COUNT(*) FROM tickets WHERE tester=?", (tester,)).fetchone()[0]

    def all(self) -> list[dict[str, Any]]:
        return [self._row(r) for r in self.conn.execute("SELECT * FROM tickets ORDER BY created_at").fetchall()]

    @staticmethod
    def _row(r: sqlite3.Row) -> dict[str, Any]:
        d = dict(r)
        d["draft"] = json.loads(d.pop("draft_json"))
        d["error_tags"] = json.loads(d["error_tags"]) if d["error_tags"] else []
        d["translation_errors"] = json.loads(d["translation_errors"]) if d.get("translation_errors") else []
        return d


def _count(items) -> dict[str, int]:
    out: dict[str, int] = {}
    for i in items:
        out[i] = out.get(i, 0) + 1
    return out


def _queue_agreement(rows: list[dict[str, Any]]) -> dict[str, Any]:
    picked = [r for r in rows if r.get("tester_queue")]
    matrix = _count(f"tester={r['tester_queue']} / router={r['draft'].get('queue')}" for r in picked)
    agree = sum(r["tester_queue"] == r["draft"].get("queue") for r in picked)
    return {"compared": len(picked), "agree": agree, "matrix": matrix}


def metrics(rows: list[dict[str, Any]]) -> dict[str, Any]:
    decided = [r for r in rows if r["expert_action"]]
    n = len(decided) or 1
    tags: dict[str, int] = {}
    for r in decided:
        for t in r["error_tags"]:
            tags[t] = tags.get(t, 0) + 1
    ratings = [r["rating"] for r in rows if r["rating"] is not None]
    vcat: dict[str, int] = {}
    for r in rows:
        for e in r["draft"]["validator_errors"]:
            c = category(e)
            vcat[c] = vcat.get(c, 0) + 1
    for r in rows:
        if r.get("translation_errors"):
            vcat["translation_mismatch"] = vcat.get("translation_mismatch", 0) + 1
    secs = sorted(r["review_seconds"] for r in decided if r.get("review_seconds"))
    langs: dict[str, int] = {}
    for r in rows:
        lg = r["draft"].get("language", "en")
        langs[lg] = langs.get(lg, 0) + 1
    status = {}
    for r in rows:
        s = r["draft"]["status"]
        status[s] = status.get(s, 0) + 1
    return {
        "testers": len({r["tester"] for r in rows}),
        "questions": len(rows),
        "decided": len(decided),
        "pending": sum(r["state"] == "pending" for r in rows),
        "sent_unchanged_pct": round(100 * sum(r["expert_action"] == "approved" for r in decided) / n, 1),
        "sent_edited_pct": round(100 * sum(r["expert_action"] == "edited" for r in decided) / n, 1),
        "rejected_pct": round(100 * sum(r["expert_action"] == "rejected" for r in decided) / n, 1),
        "copilot_handoffs": sum(r["draft"]["handoff"] for r in rows),
        "validator_caught_drafts": status.get("approved_after_retry", 0) + status.get("blocked_fallback", 0),
        "validator_status": status,
        "validator_reject_reasons": dict(sorted(vcat.items(), key=lambda x: -x[1])),
        "translations_fixed_before_send": sum(1 for r in decided if r["translation_errors"]),
        "median_review_seconds": round(secs[len(secs) // 2], 1) if secs else None,
        "languages": langs,
        "queues": _count(r["draft"].get("queue", "?") for r in rows),
        "decisions": _count(r["draft"].get("decision", "?") for r in rows),
        "decision_vs_expert": _count(f"{r['draft'].get('decision', '?')} -> {r['expert_action']}" for r in decided),
        "queue_vs_tester": _queue_agreement(rows),
        "expert_error_tags": dict(sorted(tags.items(), key=lambda x: -x[1])),
        "thumbs_up": sum(1 for x in ratings if x > 0),
        "thumbs_down": sum(1 for x in ratings if x < 0),
        "avg_draft_latency_ms": int(sum(r["draft"]["latency_ms"] for r in rows) / (len(rows) or 1)),
        **_draft_spend(rows),
        **_kb_gaps(rows),
    }


def _kb_gaps(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Questions where retrieval found no valid policy: the list of what the knowledge base is missing."""
    gaps = [r for r in rows if not r["draft"].get("retrieved") or r["draft"].get("handoff_reason") == "no matching policy"
            or "kb_gap" in (r.get("error_tags") or [])]
    gaps = [r for r in gaps if r["draft"].get("decision") != "FLAG"]
    return {"kb_gaps": len(gaps), "kb_gap_questions": [r["question"] for r in gaps[-8:]]}


def _draft_spend(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """Real token usage recorded on each draft (0 for rule-only answers that never called the model)."""
    us = [r["draft"].get("usage") or {} for r in rows]
    calls = sum(u.get("calls", 0) for u in us)
    usd = sum((u.get("cost_usd") or 0.0) for u in us)
    inp = sum(u.get("input", 0) + u.get("cache_read", 0) + u.get("cache_write", 0) for u in us)
    return {
        "draft_api_calls": calls,
        "drafts_without_model": sum(1 for u in us if not u.get("calls")),
        "draft_cost_usd": round(usd, 4),
        "draft_tokens": sum(u.get("input", 0) + u.get("output", 0) + u.get("cache_read", 0) + u.get("cache_write", 0) for u in us),
        "cost_per_question_usd": round(usd / len(rows), 5) if rows else None,
        "cache_read_share_pct": round(100 * sum(u.get("cache_read", 0) for u in us) / inp, 1) if inp else None,
    }
