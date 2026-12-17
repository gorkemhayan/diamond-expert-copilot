"""Web app for the user test.

  /            customer chat (testers role-play as jewelry shoppers)
  /expert      expert review queue (protected by EXPERT_TOKEN)
  /stats       aggregate metrics (protected by EXPERT_TOKEN)

Run: uvicorn copilot.app:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import json
import os
import re
import threading
import time
import urllib.request
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel, Field

from .drafter import BaselineDrafter
from .evidence import evidence_map
from .kb import today
from .nearest import Nearest
from .pii import mask
from .pipeline import Copilot
from .store import ERROR_TAGS, Store, metrics
from .translate import consistency_errors, translate_checked

WEB = Path(__file__).resolve().parent.parent / "web"
MAX_QUESTIONS = int(os.getenv("MAX_QUESTIONS_PER_TESTER", "10"))
# Without accounts a person can always open a new session, so two more caps protect the API budget:
# Same phone/wifi. Friends on one wifi share an IP, so the default is generous; 0 = only record, never block.
MAX_SESSIONS_PER_IP = int(os.getenv("MAX_SESSIONS_PER_IP", "10"))
MAX_TOTAL_QUESTIONS = int(os.getenv("MAX_TOTAL_QUESTIONS", "400"))    # whole test
HANDOFF_TEXT = {
    ("en", "expert"): "One of our experts will review this question.",
    ("en", "care"): "One of our experts will review this question.",
    ("tr", "expert"): "Bu soruyu bir uzmanımız değerlendirecek.",
    ("tr", "care"): "Bu soruyu bir uzmanımız değerlendirecek.",
}

@asynccontextmanager
async def _lifespan(_app):
    # Sync endpoints share one thread pool (40 by default). A model call holds a thread for seconds, so at 80
    # simultaneous testers quick requests (polls, new sessions) queued for up to 4.5 s in the load test.
    from anyio import to_thread
    to_thread.current_default_thread_limiter().total_tokens = int(os.getenv("WORKER_THREADS", "160"))
    yield


app = FastAPI(title="Diamond Expert Copilot (unofficial prototype)", lifespan=_lifespan)
copilot = Copilot()
# Offline baseline runs on every tester question too, silently, so the report can answer "why an LLM?"
shadow = Copilot(drafter=BaselineDrafter()) if copilot.drafter.name != "baseline" else None
store = Store(os.getenv("COPILOT_DB", "copilot.db"))
nearest = Nearest()
TYPING: dict[str, float] = {}      # ticket id -> last time the expert typed in its draft (memory only, never stored)


def emit(event: str, data: dict[str, Any], retries: int = 3, backoff: float = 1.0) -> threading.Thread | None:
    """Send an event to n8n (Telegram alert for the expert). Never blocks or breaks the app.
    Each event has an id and is retried with backoff if n8n is down or slow; a retry can deliver the same event
    twice (sent, but the answer was lost), so the n8n workflow drops ids it has already seen."""
    url = os.getenv("N8N_WEBHOOK_URL")
    if not url:
        return None
    body = json.dumps({"event": event, "event_id": uuid.uuid4().hex, "at": time.strftime("%Y-%m-%dT%H:%M:%S"),
                       **data}).encode()

    def _post() -> None:
        for attempt in range(retries):
            try:
                req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"})
                urllib.request.urlopen(req, timeout=5).read()
                return
            except Exception:
                if attempt < retries - 1:
                    time.sleep(backoff * (3 ** attempt))      # 1 s, 3 s

    t = threading.Thread(target=_post, daemon=True)
    t.start()
    return t


PLACEHOLDERS = {"", "change-me", "changeme", "secret", "password", "test", "1234"}


def _secret(name: str) -> str | None:
    """Treat unset or placeholder values (like the 'change-me' in .env.example) as not configured."""
    v = (os.getenv(name) or "").split("#")[0].strip()
    return None if v.lower() in PLACEHOLDERS else v


def expert_auth(x_expert_token: str | None = Header(default=None)) -> None:
    """Header only: a token in the URL would end up in browser history, logs and screenshots."""
    expected = _secret("EXPERT_TOKEN")
    if not expected:
        raise HTTPException(503, "EXPERT_TOKEN is not set (or still 'change-me'); set a real value in .env")
    if x_expert_token != expected:
        raise HTTPException(401, "wrong expert token")


def clean_tester(name: str) -> str:
    name = re.sub(r"[^A-Za-z0-9_\-]", "", name)[:24]
    if len(name) < 2:
        raise HTTPException(422, "pick a nickname of 2-24 letters/numbers")
    return name.lower()


# The example questions shown on the chat page. Copies are flagged so the report can count them separately.
EXAMPLES = ["Nişan yüzüğü alacağım, yılbaşına yetişir mi?", "Polonya'ya da gönderiyor musunuz?",
            "Aldığım yüzük büyük geldi, ne yapabilirim?", "Taksitle ödeyebilir miyim?"]
_EX = {re.sub(r"\W+", "", e.lower()) for e in EXAMPLES}


class Start(BaseModel):
    nickname: str
    code: str | None = None


class Ask(BaseModel):
    tester_queue: str | None = None   # what the tester chose: "expert" (product/purchase) | "care" (existing order)
    question: str = Field(min_length=3, max_length=600)


class Decide(BaseModel):
    action: str                       # approved | edited | rejected
    final_reply: str | None = None    # ENGLISH, the version the expert approves
    manual_translation: str | None = None  # expert's own fix if auto translation failed the check
    prior_translation_errors: list[str] = []  # what the automatic check found before the manual fix
    review_seconds: float | None = None
    note: str | None = None
    tags: list[str] = []


class Rate(BaseModel):
    rating: int
    comment: str | None = None


@app.get("/")
def chat_page() -> FileResponse:
    return FileResponse(WEB / "chat.html")


@app.get("/expert")
def expert_page() -> FileResponse:
    return FileResponse(WEB / "expert.html")


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {"ok": True, "drafter": copilot.drafter.name, "facts": len(copilot.facts), "model": model_status()}


def model_status() -> dict[str, Any]:
    """Is Claude reachable? (only meaningful with an API key; without one the app runs offline on purpose)"""
    st = getattr(copilot.drafter, "status", None)
    return st() if st else {"model_ok": True, "offline": True}


@app.get("/api/expert/status", dependencies=[Depends(expert_auth)])
def expert_status() -> dict[str, Any]:
    return model_status()


def check_access_code(code: str | None) -> None:
    if (os.getenv("TESTER_ACCESS_CODE") or "").strip() and not _secret("TESTER_ACCESS_CODE"):
        raise HTTPException(503, "TESTER_ACCESS_CODE is still 'change-me'; set a real code in .env")
    access = _secret("TESTER_ACCESS_CODE")
    if access and (code or "").strip() != access:
        raise HTTPException(403, "Wrong access code / Erişim kodu hatalı.")


def session_tester(x_session: str | None = Header(default=None)) -> str:
    """Testers are identified by a random secret their browser holds, never by the nickname alone,
    so nobody can read another tester's chat by guessing a nickname."""
    tester = store.tester_for(x_session)
    if not tester:
        raise HTTPException(401, "Session expired / Oturum bulunamadı, lütfen yeniden başla.")
    return tester


def client_ip(request: Request) -> str:
    # behind Cloudflare Tunnel the real address is in CF-Connecting-IP
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "")


@app.post("/api/session")
def start_session(body: Start, request: Request) -> dict[str, str]:
    check_access_code(body.code)
    ip = client_ip(request)
    if MAX_SESSIONS_PER_IP and store.sessions_for_ip(ip) >= MAX_SESSIONS_PER_IP:
        raise HTTPException(429, "Bu cihazdan yeterince oturum açıldı, teşekkürler! / Session limit reached for this device.")
    token, tester = store.new_session(clean_tester(body.nickname), ip)
    return {"session": token, "tester": tester}


@app.post("/api/ask")
def ask(body: Ask, tester: str = Depends(session_tester)) -> dict[str, Any]:
    if store.total_questions() >= MAX_TOTAL_QUESTIONS:
        raise HTTPException(429, "Test tamamlandı, katıldığın için teşekkürler! / The test is full, thank you!")
    if store.count_for_tester(tester) >= MAX_QUESTIONS:
        raise HTTPException(429, f"Thanks! You've reached the limit of {MAX_QUESTIONS} questions.")
    # Personal data is masked at the door: the model, the database and the expert never see it.
    question, pii = mask(body.question.strip())
    # The copilot sees the whole conversation of this session: earlier questions and what was actually sent back.
    history = store.history(tester)
    result = copilot.ask(question, history=history).to_dict()
    result["pii_masked"] = pii
    if result.get("drafter") == "baseline-fallback":
        result["fallback_reason"] = model_status().get("reason")
    result["history_turns"] = len(history)
    if shadow is not None:
        b = shadow.ask(question, history=history)
        result["shadow_baseline"] = {"decision": b.decision, "handoff": b.handoff, "cited": [f["id"] for f in b.cited_facts],
                                     "status": b.status, "reply": b.reply}
    result["nearest_eval"] = nearest.find(question, [h["customer"] for h in history])
    result["copied_example"] = re.sub(r"\W+", "", body.question.lower()) in _EX
    tq = body.tester_queue if body.tester_queue in ("expert", "care") else None
    tid = store.create(tester, question, result, tester_queue=tq)
    emit("question.created", {
        "ticket_id": tid, "question": question, "question_en": result["question_en"],
        "language": result["language"], "priority": result["priority"], "copilot_handoff": result["handoff"],
        "queue": result["queue"], "tester_queue": tq or "", "decision": result["decision"],
        "validator_status": result["status"], "router_rules": ",".join(result["router_rules"]),
        "cited_facts": ",".join(f["id"] for f in result["cited_facts"]),
        "pending": len(store.pending()),
    })
    return {"id": tid, "state": "pending"}


@app.get("/api/my")
def my_tickets(tester: str = Depends(session_tester)) -> list[dict[str, Any]]:
    items = store.for_tester(tester)
    now = time.time()
    for t in items:   # a real signal: the expert is editing this draft right now
        t["typing"] = t["state"] == "pending" and now - TYPING.get(t["id"], 0) < 8
    return items


@app.post("/api/rate/{tid}")
def rate(tid: str, body: Rate, tester: str = Depends(session_tester)) -> dict[str, bool]:
    t = store.get(tid)
    if not t or t["tester"] != tester:
        raise HTTPException(403, "not your conversation")
    store.rate(tid, tester, body.rating, mask(body.comment)[0] if body.comment else None)
    return {"ok": True}


@app.get("/api/expert/queue", dependencies=[Depends(expert_auth)])
def queue() -> list[dict[str, Any]]:
    return store.pending()


@app.post("/api/expert/decide/{tid}", dependencies=[Depends(expert_auth)])
def decide(tid: str, body: Decide):
    ticket = store.get(tid)
    if not ticket or ticket["state"] != "pending":
        raise HTTPException(404, "ticket not found or already decided")
    lang = ticket["draft"].get("language", "en")

    if body.action == "rejected":
        queue = ticket["draft"].get("queue", "expert")
        sent, problems = HANDOFF_TEXT.get((lang, queue), HANDOFF_TEXT[("en", queue)]), []
    else:
        english = (body.final_reply or "").strip()
        if not english:
            raise HTTPException(422, "final_reply (English) is required when sending")
        if re.search(r"\[EXPERT\b", english, re.I):
            raise HTTPException(422, "replace the [EXPERT: ...] note with your answer before sending")
        if body.manual_translation:
            problems = consistency_errors(english, body.manual_translation)
            if problems:
                return JSONResponse(status_code=409, content={"translation": body.manual_translation, "errors": problems})
            sent, problems = body.manual_translation.strip(), body.prior_translation_errors
        else:
            tr = translate_checked(english, lang)
            store.add_spend("translate", tr.get("usage"))
            if not tr["ok"]:
                # Nothing is sent. The expert sees the translation and the problems and fixes it by hand.
                return JSONResponse(status_code=409, content={"translation": tr["text"], "errors": tr["errors"]})
            sent, problems = tr["text"], []
    try:
        store.decide(tid, body.action, body.final_reply, body.note, body.tags, customer_lang=lang, sent_text=sent,
                     translation_errors=problems, review_seconds=body.review_seconds)
    except ValueError as exc:
        raise HTTPException(422, str(exc))
    emit("question.decided", {
        "ticket_id": tid, "expert_action": body.action, "language": lang, "review_seconds": body.review_seconds,
        "queue": ticket["draft"].get("queue", "expert"),
        "translation_fixed": bool(problems), "error_tags": ",".join(body.tags),
    })
    return {"ok": True, "sent_text": sent}


class EvidenceReq(BaseModel):
    text: str = Field(max_length=4000)
    facts: list[str] = []
    tid: str | None = None       # the ticket: its customer messages count as a source for their own numbers


@app.post("/api/expert/evidence", dependencies=[Depends(expert_auth)])
def evidence(body: EvidenceReq) -> list[dict[str, Any]]:
    """Re-check the evidence map while the expert edits the draft."""
    by_id = {f.id: f for f in copilot.facts}
    said = ""
    t = store.get(body.tid) if body.tid else None
    if t:
        said = " ".join([h["customer"] for h in store.history(t["tester"], before=t["created_at"])] + [t["question"]])
    valid = [f for f in copilot.facts if f.status(today()) == "valid"]
    return evidence_map(body.text, [by_id[i] for i in body.facts if i in by_id], valid, said)


@app.post("/api/expert/typing/{tid}", dependencies=[Depends(expert_auth)])
def typing(tid: str) -> dict[str, bool]:
    t = store.get(tid)
    if t and t["state"] == "pending":
        TYPING[tid] = time.time()
    return {"ok": True}


@app.get("/api/expert/recent", dependencies=[Depends(expert_auth)])
def recent() -> list[dict[str, Any]]:
    return store.recent_decided()


@app.get("/api/expert/tags", dependencies=[Depends(expert_auth)])
def tags() -> list[str]:
    return ERROR_TAGS


@app.get("/api/stats", dependencies=[Depends(expert_auth)])
def stats() -> dict[str, Any]:
    m = metrics(store.all())
    # Business impact needs a measured baseline: median seconds to answer by hand (see docs/EVALUATION_REPORT.md).
    try:
        m["manual_seconds_per_reply"] = float(os.getenv("MANUAL_SECONDS_PER_REPLY", "") or "nan")
    except ValueError:
        m["manual_seconds_per_reply"] = float("nan")
    if m["manual_seconds_per_reply"] != m["manual_seconds_per_reply"]:
        m["manual_seconds_per_reply"] = None
    m["sent"] = m["decided"] - round(m["decided"] * m["rejected_pct"] / 100) if m["decided"] else 0
    tr_usd, tr_calls = store.spend("translate")
    m["translate_cost_usd"], m["translate_api_calls"] = round(tr_usd, 4), tr_calls
    m["total_cost_usd"] = round(m["draft_cost_usd"] + tr_usd, 4)
    m["translate_tokens"] = store.spend_tokens("translate")
    m["total_tokens"] = m["draft_tokens"] + m["translate_tokens"]
    return m
