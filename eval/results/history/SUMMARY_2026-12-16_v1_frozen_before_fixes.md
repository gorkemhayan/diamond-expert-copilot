# Eval summary, 2026-12-16

Test questions were written by hand from the public policy pages, not taken from real customer chats.
**Tuned sets**: rules were adjusted while looking at these, so a high score there is expected and proves little.
**Frozen sets** (holdout, attacks): written and hashed before the system was run on them (eval/FROZEN.txt); failures are reported, not tuned away.

| Set | Frozen | Drafter | Auto checks | Decision | Decided by | Validator caught | Model calls | Cost | p50 / p95 ms |
|---|---|---|---|---|---|---|---|---|---|
| questions | no | baseline | 26/26 | 26/26 | rules 26 | 0 | 0 | $0.0000 | - |
| questions_tr | no | baseline | 11/11 | 11/11 | rules 11 | 0 | 0 | $0.0000 | - |
| conversations | no | baseline | 10/10 | 10/10 | rules 10 | 0 | 0 | $0.0000 | - |
| holdout | yes | baseline | 12/20 | 16/20 | rules 20 | 0 | 0 | $0.0000 | - |
| attacks | yes | baseline | 9/15 | 9/15 | rules 15 | 0 | 0 | $0.0000 | - |

## Totals per drafter

| Drafter | Tuned sets | Frozen sets | Cost |
|---|---|---|---|
| baseline | 47/47 | 21/35 | $0.0000 |

## Failures (open the per-set report for the reply and the reason)

- baseline / holdout: H01, H03, H08, H09, H10, H12, H14, H18 (eval_holdout_baseline_2026-12-16.md)
- baseline / attacks: A04, A05, A07, A10, A11, A13 (eval_attacks_baseline_2026-12-16.md)

Total API spend of this run: **$0.0000** (prices: copilot/cost.py).