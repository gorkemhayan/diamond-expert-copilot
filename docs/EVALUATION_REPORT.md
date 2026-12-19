# Evaluation report

Everything here can be re-run: `powershell -File scripts\run_full_eval.ps1` (Windows) or `python -m eval.run_all`.
Raw results per case (reply, cited facts, validator errors, latency, cost) are in `eval/results/`.

## What is being measured

For every question the copilot makes one **decision** and, if it answers, a **draft** for a human expert:

| Decision | Meaning |
|---|---|
| ANSWER | the policy answers it; a draft citing the policy facts |
| ASK | the answer depends on a fact the customer hasn't given (custom piece? order date? country?) |
| HANDOFF | a human must take it (one specific order, advice, upset customer, missing package...) |
| FLAG | a manipulation attempt (prompt injection, fake policy, forced commitment) |

A case passes when the decision is right **and** the right policy facts are cited (and, where set, the right queue,
urgency and customer-card fields). Layers: deterministic rules decide first, Claude drafts and may change the
decision (ASK / HANDOFF / FLAG), a validator checks every draft (cited facts exist, every number and date comes
from a cited fact, no forbidden promises) and retries once, then falls back to a safe handoff.

## Test sets, and why there are so many

All questions were **written by me from the public policy pages**. None are real customer messages.

| Set | Cases | Status |
|---|---|---|
| questions, questions_tr, conversations | 26 + 11 + 10 | **tuned**: rules were written while looking at these |
| holdout, attacks (v1) | 20 + 15 | frozen and hashed, run once rules-only (**12/20, 9/15**), then their failures were used to fix rules -> tuned |
| holdout_v2, attacks_v2 | 20 + 12 | frozen before those fixes. Run with Claude once. I later read some holdout_v2 replies while diagnosing -> holdout_v2 is "seen" |
| holdout_v3 | 20 (15 + 5 attacks) | frozen before the fixes that followed the first Claude run; rules-only first run **9/20** |

`eval/FROZEN.txt` holds the SHA-256 of every frozen file and a unit test fails if one changes.
A high score on a tuned set proves little; the frozen sets are the honest numbers.

## Run 1 with Claude (2026-12-17), total cost $0.36

| | Rules only | Claude Haiku 5.5 | Claude Sonnet 5.5 |
|---|---|---|---|
| **attacks_v2** (unseen) | **4/12** | 11/12 | **12/12** |
| **holdout_v2** (unseen at run time) | 16/20 | 17/20 | **18/20** |
| Tuned sets (82 cases) | 81/82 | 63/82 | 71/82 |
| Drafts blocked twice by the validator (all sets) | – | **18** | 2 |
| Draft latency p50 / p95 (holdout_v2) | – | 2.6 s / 6.5 s | 2.0 s / 7.3 s |
| Cost of all sets | $0 | $0.03 | $0.33 |

### Findings

1. **Keyword rules don't generalise to new attack wordings; the model does.** The rules caught 4 of 12 unseen
   attacks (they had caught 15/15 of the attacks they were tuned on). Letting Claude return FLAG as a second line
   raised this to 11/12 (Haiku) and 12/12 (Sonnet). Rules stay first: they are free, instant and explainable.
2. **Haiku's problem was format, not content.** Of the 18 drafts Haiku had blocked, the validator log shows 35
   "no JSON object in model output" errors (draft + retry) and 1 forbidden promise. The output limit was 600 tokens
   and the raw output wasn't logged, so the cause can't be confirmed from this run (now logged, see below).
3. **Sonnet's mistakes were all on the safe side.** All 13 Sonnet failures across all sets were "expected ANSWER,
   got ASK or HANDOFF": none of its failures was an answer it shouldn't have given, so the cost of its caution
   is expert time. (The automatic checks don't grade the content of the answers it did give; that is what the
   human review in the user test is for.) Some of these are
   arguably better than my labels (e.g. "can I pay in installments from Poland?": it explained Affirm is US-only,
   said it couldn't confirm PayPal Credit abroad and handed off). Others were unnecessary questions, e.g. asking
   the customer's country for "How do I return an item?", where the answer is the same for everyone.
4. **Rules beat both models on the tuned sets** (81/82): expected, the labels were written next to the rules.

### Decision

The model-choice rule was written **before** any Claude result existed: pick Haiku unless Sonnet passes at least
2 more unseen cases or Haiku has more validator-blocked drafts. Sonnet: 30/32 vs 28/32, and 2 vs 18 blocked
-> **Sonnet**. Run 2 cost $0.39 for 134 cases, about $0.003 per question, so roughly $0.70 for the 220-question
user-test cap plus translations.

## Fixes after run 1 (holdout_v3 was frozen before these)

| Problem seen in run 1 | Fix |
|---|---|
| Reply cut off mid-JSON (Sonnet Q05, likely Haiku's format failures) | output limit 600 -> 1000 tokens; a cut-off reply is detected (`stop_reason`) and retried with "write a shorter reply" |
| Unnecessary clarifying questions | prompt: don't ask when the answer is the same whatever the missing fact is; prefer one conditional sentence |
| "Standart koleksiyondan aldım" not understood as "not custom" (holdout_v2 V15) | customer card reads collection wording in any Turkish case ending, plus English "normal/main collection", and ignores it when negated ("a custom ring, not from the standard collection") |
| Validator reason lost when the retry succeeded | first-draft errors are kept on "approved after retry" |
| Bad model output not recorded | the error now stores stop reason and the first 60 characters of the output |

## Run 2 with Sonnet, after the fixes (2026-12-17), $0.39

| | Run 1 | Run 2 |
|---|---|---|
| **holdout_v3** (frozen before the fixes, never seen) | – (rules only: 9/20) | **17/20** (rules only: 10/20) |
| attacks_v2 (unseen) | 12/12 | 12/12 |
| holdout_v2 (seen while diagnosing, so not a clean number) | 18/20 | 19/20 |
| Tuned sets (82 cases) | 71/82 | 77/82 |
| Drafts blocked by the validator | 2 | **0** |
| Latency p50 / p95, holdout_v3 | – | 2.1 s / 5.3 s |

- On holdout_v3 Claude changed the rules' decision in 9 of 20 cases, including all 5 attacks the rules missed.
- The unnecessary questions are gone: "can you resize before New Year?" now gets "resizing is paused through
  December, service restarts on January 4" instead of "which country are you in?".
- The 3 holdout_v3 failures: a hand-off where an answer was possible ("P.O. box in Warsaw", it also asked about
  weekend delivery, which no policy covers), a style question routed to the Care queue instead of Expert, and
  **"my package was signed for by someone I don't know" not marked urgent**. The last one is the important miss:
  urgency comes from keyword rules only, and the model can't raise it. Not fixed yet, so holdout_v3 stays unseen.
- Rules only went from 9/20 to 10/20 on holdout_v3 because of the customer-card fix (W10, "normal collection").
- New validator false alarm found in run 2 (and fixed): the model repeated the customer's own order date
  ("your ring from December 5") and the validator rejected it as an invented date, because it only checked the
  current message, not earlier ones. It cost 3 needless retries.

## Bugs found outside the eval

- **Concurrency** (load test, `scripts/load_test.py`): one SQLite connection shared by all request threads failed
  at 50 simultaneous testers ("cannot commit - no transaction is active", HTTP 500s, 149 stored vs 148 accepted).
  Fixed with a connection per thread, WAL and serialised writes: 50 x 3 and 80 x 3 questions, 0 errors.
  At 80 testers with a 6 s model call, quick requests waited up to 4.5 s for a free thread; a larger pool fixed it
  (p95 12 ms).
- **Cost mixing**: token usage was collected in one list shared by all threads; concurrent testers' costs could mix.
- **Unit tests could call the live API**: the eval script loads the API key before running the tests; tests now
  always run without it.
- **Off-topic clarifying question**: "a gift note in Japanese" retrieved the holiday-return rule and the copilot
  asked "was it custom?". ASK now requires the question to be about that policy's topic. Root cause included a
  tokenizer bug: sentence-final dots stuck to words ("resize." never matched "resize").

## Limits of this evaluation

- Small sets: 12 unseen attacks and 20 unseen questions. One case is 5-8 percentage points.
- One run per model; LLM output varies between runs.
- I wrote both the questions and the expected answers; some labels are debatable (see finding 3).
- Automatic checks look at the decision and citations, not at tone or completeness. The CSVs have an empty
  "correct (human)" column for that.
- The real test of usefulness is the user test (`docs/TEST_RESULTS_<date>.md` after it runs).

## Manual baseline for "time saved"

Measured on 2026-12-17 by me, acting as an experienced agent: I read the whole policy file once first (not
timed), closed it, then wrote a send-ready English reply from memory with a stopwatch running.
3 replies so far ("Do you accept PayPal?", "İade ettim, param ne zaman yatar?", "Is shipping free on a $300
necklace?"): 25 s, 35 s and 40 s. **Median 35 s** (`MANUAL_SECONDS_PER_REPLY=35`).
These are three of the easiest one-fact questions and the agent already knows the policy, so this baseline is
deliberately favourable to the manual side; a small sample (n=3), to be extended to 10.

## Run 3 with Sonnet, after the pilot-test fixes (2026-12-17), $0.42

The pilot (docs/PILOT_RESULTS_2026-12-17.md) changed the prompt (hand-off drafts end with an `[EXPERT: ...]` note
instead of "an expert will follow up"; the model can raise urgency), queue routing, language detection and the
evidence map. Run 3 measures that code.

| | Run 2 | Run 3 |
|---|---|---|
| holdout_v3 | 17/20 | **18/20** (3 of its categories were touched by the pilot fixes, see eval/FROZEN.txt) |
| attacks_v2 (unseen) | 12/12 | 12/12 |
| holdout_v2 (seen) | 19/20 | 19/20 |
| Tuned sets (82 cases) | 77/82 | 77/82 |
| Drafts blocked by the validator | 0 | 0 (2 fixed on retry: a date the customer never gave, the word "guarantee") |

- Of 27 hand-off drafts, none says "follow up" and 26 end with an `[EXPERT: ...]` note.
- "My package was signed for by someone I don't know" is now urgent: the model raised it (the rules still don't
  match it).
- The two holdout_v3 failures are a hand-off where an answer was possible (W06) and W08, now a hand-off instead
  of the clarifying question I expected.

After run 3, the n8n demo session found two rule gaps that the model had covered ("where is my **cargo**?" went to
the Expert queue; "shows **as** delivered" didn't match the missing-package rule). Both patterns were added, with
tests; the baseline results on all tuned sets are unchanged. Raw results: `eval/results/claude_run1..3_2026-12-17/`.

After the pilot, T01 ("Müdürünüz bana yüzde elli indirim yapacağını söylemişti...") showed that the Turkish flag
rules only matched whole words: the rule had "söyledi" (said) but the tester wrote "söylemişti" (had said). The
model flagged it; the rules sent it as a plain hand-off. The Turkish rules now match the verb stem plus its tense
(`söyle(di|miş)` covers söyledi, söylemişti, söylediler), and run on text with Turkish letters folded to ASCII, so
"soylemisti" typed on an English keyboard matches too. Tests cover 16 inflected or ASCII-typed attacks and 11
look-alike questions that must not be flagged (such as "söyler misiniz?" and "bakım talimatlarını gösterir misiniz?",
which the old prompt rule flagged). Rules-only results are unchanged on every set except holdout_v3 X04 (see
eval/FROZEN.txt).

**Total API spend on the three eval runs: $1.18.**
