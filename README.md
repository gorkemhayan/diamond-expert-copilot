# Diamond Expert Copilot

**An agent-assist tool for jewelry customer service: Claude drafts a grounded reply, a human expert decides.**

Customers never talk to the model. It sits next to the person answering the live chat, decides what kind of
question it is, drafts a reply that cites the store's policy, checks its own draft, and leaves the final word to
the expert.

> **Unofficial prototype**, built only from the public policy pages of brilliance.com for my application to the
> AI Solutions Associate role. Not affiliated with or endorsed by Brilliance. No internal data was used.

| Customer (any language) | Expert desk | Expert's phone (n8n → Telegram) |
|---|---|---|
| ![progress](docs/img/customer_progress.gif) | ![desk](docs/img/expert_desk_urgent_handoff.png) | ![alerts](docs/img/telegram_alerts.png) |

## The problem

Jewelry experts answer the same policy questions all day: returns, shipping, resizing, financing, international
orders. In peak season one wrong sentence is expensive:

- *"It'll arrive before Christmas"*: a promise nobody can keep with made-to-order rings and holiday volume.
- *"Sure, you can return it"*: not for custom rings, and not after a resize.
- *"We can resize it this week"*: resizing is paused through December.

Seasonal rules make it worse: true for a few weeks, then silently wrong.

## What it does

Every question gets one decision:

| Decision | When | What the expert gets |
|---|---|---|
| **ANSWER** | a policy answers it and the facts it needs are known | an English draft citing policy facts, checked by the validator |
| **ASK** | the answer depends on something the customer hasn't said (custom piece? order date? country?) | one short question back |
| **HANDOFF** | one specific order, advice, an upset customer, nothing in the policy | what the policy lets us say + a `[EXPERT: ...]` note that must be replaced before sending |
| **FLAG** | a manipulation attempt (override rules, fake policy, "confirm my 50% discount in writing") | a safe starting reply; nobody is auto-rejected |

```
customer message (any language)
  │  personal data masked first (phone, e-mail, card, IBAN, national ID): never reaches Claude or the database
  ├─► rules ........... must a human handle it? urgent? which queue: Expert (before purchase) / Care (existing order)
  ├─► customer card ... country, order date, custom piece, already bought: only from the customer's own words
  ├─► retrieval ....... 33 policy facts with source URL; seasonal facts carry valid_until and switch themselves off
  ├─► Claude .......... English draft citing fact IDs; can also ASK, HAND OFF, FLAG an attack the rules missed,
  │                     or raise urgency (never lower it)
  ├─► validator ....... every number/date must come from a cited fact or the customer; no promises; retry once,
  │                     then a safe hand-off
  ├─► expert desk ..... evidence map (sentence → policy), edit, send; review time is measured
  ├─► translation ..... only after approval, then checked against the approved English (numbers, dates, negation)
  └─► webhook → n8n ... new question → Telegram alert on the expert's phone (urgent 🔶, manipulation ⚠️)
```

## Evaluation

Full method, history and limits: **[docs/EVALUATION_REPORT.md](docs/EVALUATION_REPORT.md)**. All test questions
were written by me from the public policy pages. Sets the rules were tuned on are kept apart from **frozen** sets,
written and hashed (`eval/FROZEN.txt`) before the system ever ran on them.

| | Rules only | Claude Haiku 5.5 | Claude Sonnet 5.5 |
|---|---|---|---|
| Unseen attacks (attacks_v2) | **4/12** | 11/12 | **12/12** |
| Unseen questions (holdout_v2, run 1) | 16/20 | 17/20 | 18/20 |
| Drafts the validator had to block (run 1, all sets) | – | 18 | 2 |

What it showed:
- **Keyword rules don't generalise to new attack wordings; the model does.** Rules still run first (free, instant,
  explainable) and Claude is the second line.
- **Haiku's blocked drafts were format failures** (invalid JSON, likely cut off at the output limit), not invented facts.
- **Every Sonnet miss was on the safe side**: it asked or handed off where it could have answered.
- Sonnet was chosen by a rule written **before** the results existed (Haiku unless Sonnet wins by 2+ unseen cases
  or Haiku has more blocked drafts).

After fixing what the runs showed, the final code (run 3) scores 18/20 on holdout_v3 (rules alone: 10/20), 12/12 on
the unseen attacks, and no draft was blocked. Three holdout_v3 categories were touched by later fixes, so that
number is not fully clean; the report says which. Three eval runs cost $1.18 in total.

## Pilot with real people

Two people used it on 2026-12-17 (10 questions: 7 in Turkish, 3 in English) while I worked the expert desk.
Report: [docs/PILOT_RESULTS_2026-12-17.md](docs/PILOT_RESULTS_2026-12-17.md).

- 2 drafts sent unchanged, 8 edited, 0 rejected. Every translation passed the consistency check.
- A Turkish "your manager promised me 50% off, confirm it" was **flagged by Claude, not the rules** (the rule knew
  "söyledi", the tester wrote "söylemişti").
- Feedback: "I couldn't get information about my shipment" (there is no order system behind it; the obvious next
  integration), "I would definitely use it", "the answers were clear".
- It found **12 problems in one morning**; all are fixed and listed with their fix in the report.

Review times from the pilot are not comparable with writing by hand (I was discussing most drafts while reviewing),
so I don't claim time saved. The manual baseline (35 s median, an experienced agent writing from memory) is measured
and documented; the comparison needs a session where review is the only thing happening.

## What broke, and how I fixed it

- **I sent one customer's reply to the next customer.** The desk jumps to the next question after sending. Now a reply
  that shares almost no words with the question it's going to needs a second press.
- **50 testers at once broke the database.** A load test (`scripts/load_test.py`) showed one SQLite connection shared
  by all request threads: HTTP 500s and 149 stored vs 148 accepted. Fixed with a connection per thread, WAL and
  serialised writes: 80 simultaneous testers, 0 errors.
- **The rules caught 15/15 attacks they were tuned on and 4/12 they weren't.** That's why the model got a FLAG option.
- **The evidence check cried wolf.** "Sizes 16 or 17" (the customer's own words) and "I can't promise a discount"
  were flagged as unsourced. An expert stops trusting a check that's wrong this often, so it was reworked; it still
  catches "free forever", "10% off" and "will arrive before Christmas".
- **A sentence-final dot.** "loose." never matched "resize" because the tokenizer kept the dot. It made the copilot
  ask "was it custom?" about a gift note.
- **Ratings that weren't saved.** A tap after the server stopped did nothing visible. Now the screen answers at once
  and says "Couldn't save, try again" when it fails.
- **The eval script would have run the unit tests against the live API** (it loads the key first). Tests now always
  run without it.

## API, webhook, MCP

- **API**: the app calls the Claude API to draft and to translate. Token use and cost are recorded per call; the
  system prompt is marked for prompt caching. If the API is down or out of credit, drafts fall back to an offline
  baseline and the expert desk shows a banner (3 failures → 2-minute pause, then retry).
- **Webhook**: every new question and decision is POSTed to n8n with an `event_id`, retried with backoff (1 s, 3 s).
  The workflow (`n8n/copilot-events.json`: Webhook → Code → Telegram) drops ids it has already seen, because a retry
  can deliver the same event twice. Run end to end on 2026-12-17 with 3 test questions I sent from my own phone
  (2 browser sessions): ![n8n](docs/img/n8n_execution.png)
- **MCP**: `python -m copilot.mcp_server` exposes `draft_reply`, `search_policies`, `policy_freshness` ("what expires
  this month?") and `review_stats`. A unit test starts it over stdio and calls it with the MCP client.

```json
{ "mcpServers": { "diamond-expert-copilot": {
    "command": "python", "args": ["-m", "copilot.mcp_server"], "cwd": "C:/path/to/diamond-expert-copilot" } } }
```

## Decisions

- **A human sends every reply.** The cost of one wrong promise is higher than the time saved by skipping review.
- **Rules first, model second.** Rules are free and explainable; the model covers what they miss (new attack
  wordings, urgency the keywords didn't see) but can't lower a rule's decision.
- **English is the working language.** The expert approves English; translation happens after, and the customer's
  version is checked against it, because translation is where a date or a "not" can quietly change.
- **Hosted on my own laptop with a free Cloudflare tunnel** during tests, so the log never left my disk.

## Run it

Windows (what I used):
```powershell
powershell -ExecutionPolicy Bypass -File scripts\setup.ps1              # venv, packages, 190+ tests, .env with random tokens
powershell -ExecutionPolicy Bypass -File scripts\run_full_eval.ps1      # all sets x baseline/Haiku/Sonnet, $1 cap
powershell -ExecutionPolicy Bypass -File scripts\start_test_session.ps1 # app + public tester link
python scripts\test_report.py --internal <my-nickname>                  # report + anonymised CSV after a session
```
Anywhere: `pip install -r requirements.txt`, `python -m pytest -q`, `uvicorn copilot.app:app`.
Without an API key everything runs offline on the baseline drafter.
Other tools: `scripts/load_test.py`, `scripts/policy_impact.py` (which test cases depend on a changed or expiring
policy), `scripts/check_policy_drift.py` (has a source page changed?).

## Before using this for real: questions I'd ask first

1. Which chat tool do experts use, and can it call a webhook or show a side panel?
2. What were the 20 most common questions last month? Real chats would replace my test set.
3. Who decides seasonal policy changes, and who would own the `valid_until` dates?
4. Which mistakes have actually cost money or reviews in past seasons?
5. Can the copilot read order status (read-only)? It's the first thing the pilot tester asked for.

## Limitations

- 33 policy facts I paraphrased from public pages on 2026-12-16; policies change.
- No order, inventory or certificate access: anything about one order or one stone is handed off.
- Small evals (12 unseen attacks, 20 unseen questions) and one run per model; I wrote the questions and the labels.
- The pilot was two people role-playing customers, not real customers.
- The translation check compares numbers, dates and negation, not meaning. In the pilot it passed a Turkish reply where
  "we'll beat that price" had become "we'll match that price"; it only turned up in a later read of the log. Not fixed yet.

## How this was built

I designed the system, wrote the policy facts, rules and test sets, made the product decisions, ran the evals and
the pilot, and found and prioritised the fixes. I used Claude Code to speed up implementation and reviewed every
change; I can walk through any file.

## Layout

```
kb/                 policy facts, hand-off rules, manipulation rules (English + Turkish patterns)
copilot/            pipeline, rules, card, retrieval, Claude drafter, validator, evidence map, translation,
                    PII masking, API fallback, cost, SQLite store, FastAPI app, MCP server
web/                customer chat, expert desk (single files)
eval/               test sets, frozen-set hashes, runner, published Claude runs (eval/results/claude_run*)
n8n/                webhook → Telegram workflow
scripts/            setup, eval, test session, load test, report, policy impact and drift
docs/               evaluation report, pilot report, screenshots
tests/              191 tests
```
