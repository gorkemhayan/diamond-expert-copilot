"""MCP server: use the copilot from Claude Desktop / Claude Code / Cursor.

Tools:
  draft_reply(question)        full pipeline: route, retrieve, draft, validate
  search_policies(query)       just the retrieval step, with sources and validity
  policy_freshness()           which time-limited rules expire soon or already expired
  review_stats()               metrics from the user test

Run (stdio): python -m copilot.mcp_server
"""

from __future__ import annotations

import os
from datetime import date, timedelta
from typing import Any

from mcp.server.mcpserver import MCPServer

from .kb import today
from .pipeline import Copilot
from .store import Store, metrics

server = MCPServer(
    name="diamond-expert-copilot",
    instructions=("Grounded reply drafts for jewelry customer service. Drafts are for a human expert to review; "
                  "never present them as sent or as company commitments."),
)
_copilot: Copilot | None = None


def cop() -> Copilot:
    global _copilot
    if _copilot is None:
        _copilot = Copilot()
    return _copilot


@server.tool(description="Draft a reply to a customer question, with cited policy facts and the validator verdict.")
def draft_reply(question: str) -> dict[str, Any]:
    r = cop().ask(question).to_dict()
    keep = ("reply", "question_en", "language", "handoff", "handoff_reason", "priority", "clarifying_question",
            "cited_facts", "status", "validator_errors", "router_rules")
    return {k: r[k] for k in keep}


@server.tool(description="Search the policy knowledge base. Returns facts with source URL and validity status.")
def search_policies(query: str, k: int = 5) -> list[dict[str, Any]]:
    return [{"id": f.id, "score": s, "status": f.status(), "text": f.text, "source": f.source,
             "valid_until": f.valid_until} for f, s in cop().retriever.search(query, k=k)]


@server.tool(description="List time-limited policies: expired ones and ones expiring within `days` days.")
def policy_freshness(days: int = 30) -> list[dict[str, Any]]:
    now = today()
    out = []
    for f in cop().facts:
        if not f.valid_until:
            continue
        until = date.fromisoformat(f.valid_until)
        if until < now or until <= now + timedelta(days=days):
            out.append({"id": f.id, "valid_until": f.valid_until, "status": f.status(), "text": f.text})
    return out


@server.tool(description="Aggregate metrics from the expert review log (user test).")
def review_stats() -> dict[str, Any]:
    return metrics(Store(os.getenv("COPILOT_DB", "copilot.db")).all())


if __name__ == "__main__":
    server.run("stdio")
