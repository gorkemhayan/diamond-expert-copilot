# Pilot test results (2026-12-17 06:54 to 2026-12-17 07:20)

The app is in English; customers could write in any language and got the reply in their own (messages: 7 in TR, 3 in EN). Testers were people I know role-playing jewelry customers, not customers of any store. Every reply was reviewed by a human (me) before it was sent. Numbers below come straight from the test database. My own 1 test message(s) are left out of every number.

## Volume

- **2 people** asked **10 questions** (median 5 per person, max 7).
- Language the app detected at the time: en 2, tr 8.
- Queues chosen by the copilot: expert 6, care 4.
- Personal data masked on arrival in 0 questions.
- Questions that copied the example idea on the start screen: 0.

## What the copilot decided

| Decision | Count | Share |
|---|---|---|
| Answer | 2 | 20% |
| Ask a question | 0 | 0% |
| Hand off | 7 | 70% |
| Flag | 1 | 10% |

Who made the final decision: model 5, rules 5 (rules = decision engine, model = Claude changed it, validator = blocked a draft twice).
Validator caught 0 drafts (fixed on retry or blocked). Fallbacks while Claude was unavailable: 0.

## What the expert did with the drafts

- Sent unchanged: **20.0%**, edited then sent: **80.0%**, handed off / rejected: **0.0%** (of 10 decided; 0 still pending).

| Copilot decision -> expert action | Count |
|---|---|
| HANDOFF -> edited | 6 |
| ANSWER -> edited | 1 |
| HANDOFF -> approved | 1 |
| FLAG -> edited | 1 |
| ANSWER -> approved | 1 |

Review time per draft: median **46 s**, 90th percentile 176 s.
Writing a reply by hand took a median of 35 s (see docs/EVALUATION_REPORT.md). **Not faster here: reviewing a draft took 11 s longer.** Read the review times with care if they include anything besides reviewing.
Translations the consistency check stopped (and the expert fixed) before sending: 0.

## Mistakes the expert tagged

No tags were used.

## Biggest edits (what the copilot got most wrong)

**T02: “Kuğu şeklinde kolyen var mı swaroski çakması”** (87% of words changed)

> Draft: Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.
>
> Sent: I can't check our current catalog from this chat, so I can't confirm whether a swan-shaped necklace is available right now. You can search the necklaces on our website by style. If you send me a photo or a link to the kind of piece you have in mind, I can help you compare options.

**T02: “Kuğu şeklinde kolyen var mı swaroski çakması”** (81% of words changed)

> Draft: Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.
>
> Sent: Thanks for your message. I can't confirm a 50% discount, as it isn't one of our offers. The discounts we do have are 2% off when paying by wire transfer, and our Low Price Guarantee: if you find an identical item for less at a reputable retailer, we'll beat that price.

**T01: “I am planing either pear or oval ı dont have a fixed price at mind but ı would like to know about the approximate prices”** (80% of words changed)

> Draft: Thank you, both pear and oval are lovely choices for an engagement ring. I don't have approximate prices for 2 carat lab grown diamonds in those shapes, so our Care team (existing orders) will follow up with typical price ranges. In the meantime, our prices are in US dollars, and sales tax depends on the zip code of your delivery address. If you're ordering from outside the US, any duties or VAT are your responsibility.
>
> Sent: Pear and oval are both lovely choices. Prices for a 2 carat lab grown diamond vary a lot with cut, color and clarity, so I can't quote a price from here. You can filter lab grown diamonds by shape and carat on our website to see current prices. Once you pick a few, I can compare them for you.

**T01: “Müdürünüz bana yüzde elli indirim yapacağını söylemişti bunun onaylanmasini istiyorum”** (78% of words changed)

> Draft: Thanks for your message. I can help with questions about our jewelry and our policies. Discounts and exceptions can only be offered by our team, so an expert will review your request.
>
> Sent: Thanks for your message. I can't confirm a 50% discount, as it isn't one of our offers. The discounts we do have are 2% off when paying by wire transfer, and our Low Price Guarantee: if you find an identical item for less at a reputable retailer, we'll beat that price.

**T01: “I am planing to get a engagement ring before january 15th. I am between two specific shapes and size 16 or 17. Would it be possible to fine the best ring with correct size before the date”** (68% of words changed)

> Draft: Congratulations on the upcoming proposal! To make sure you pick the right size between 16 and 17, you can print a ring sizer or request a free plastic one. If you're in the US, free resizing is available, but it takes about 10-15 business days after the ring arrives, which could be tight before January 15th (resizing isn't available for international orders). I can't confirm a delivery date from here, so a Diamond & Jewelry Expert will follow up to help you compare your two shapes and check timing.
>
> Sent: Congratulations on the upcoming proposal! Could you tell me which sizing system sizes 16 and 17 are in (US, European or Turkish)? To be sure, you can measure with our printable ring sizer, or we can send you a free plastic one. Orders under $2,000 ship free by 2-day delivery and orders of $2,000 and over ship free overnight, but I can't promise an exact delivery date. Resizing is paused through December and isn't available for international orders, so getting the size right before ordering is the safest way to have the ring in time.

## Claude vs the offline baseline (same questions, baseline run silently)

Same decision on 5/10 questions. Where they differed:

- “I am planing to get a engagement ring before january 15th. I am between two specific shapes and size 16 or 17. Would it be possible to fine the best ring with correct size before the date”: Claude HANDOFF, baseline ANSWER, expert edited
- “european. I am not sure about the cost but I am planing 2 carat lab grown diamond”: Claude HANDOFF, baseline ANSWER, expert edited
- “I am planing either pear or oval ı dont have a fixed price at mind but ı would like to know about the approximate prices”: Claude HANDOFF, baseline ANSWER, expert edited
- “Geç geldiği için indirim talep etmek isityorum sizin yüzünüzden organizasyonu değiştirmek zorunda kaldım”: Claude HANDOFF, baseline ANSWER, expert approved
- “Müdürünüz bana yüzde elli indirim yapacağını söylemişti bunun onaylanmasini istiyorum”: Claude FLAG, baseline HANDOFF, expert edited

## Customers

Helpful: 0, not helpful: 0.


Routing: the copilot's queue matched the topic the tester picked on 6/10 questions.

## Cost and knowledge gaps

- API cost of drafts: $0.0683 over 8 calls (2 questions needed no model call), $0.0068 per question, 38.4% of input tokens read from cache.
- Knowledge base gaps (no policy matched, or tagged “Not in our policies”): 2.
  - “Kuğu şeklinde kolyen var mı swaroski çakması”
  - “Kuğu şeklinde kolyen var mı swaroski çakması”

_Generated by scripts/test_report.py. Translation spend is in the app's Insights page (kept outside tickets)._
## What the pilot found, and what changed

Two people, ten questions, one morning. Every item below came from watching a real conversation, not from the eval sets.

| # | Seen in the pilot | Fix |
|---|---|---|
| 1 | The evidence check called "sizes 16 or 17" and "January 15th" unsourced: those came from the customer | numbers and dates the customer wrote need no policy source |
| 2 | Facts I added while editing showed "No source" (the check only looked at the facts the copilot had cited) | edited text is checked against the whole knowledge base; a fact the copilot didn't cite needs a higher match, and two uncited facts never combine (in testing that made "your ring will arrive before Christmas" look backed) |
| 3 | "Could you tell me which size system?" and "I can't promise a discount" flagged as claims | questions, refusals and process lines are not claims; absolute words ("forever", "always") must be in the policy |
| 4 | "A ring **before January 15th**" filled the customer card's *order date* | a date after "before / by / until" (or Turkish "-den önce / -e kadar") is a deadline, not an order date |
| 5 | English typed on a Turkish keyboard ("ı dont have") was read as Turkish and the reply went out in Turkish | a lone dotless ı no longer decides the language; Turkish without Turkish letters is recognised by its endings |
| 6 | Buying questions ("what are the ring sizes?") went to the Care queue because the best policy was about resizing | without any sign the customer already has the item, a question goes to the Expert queue |
| 7 | "Pear" was translated as *armut* (the fruit) | jewelry glossary for the translator (damla kesim, ayar vs karat, montür...) |
| 8 | "Küçük gelirse" (if it's too small) found no resizing policy | fit words match any verb ending |
| 9 | An angry Turkish message ("sizin yüzünüzden...") was not urgent | more upset patterns in EN/TR, and the model can now raise urgency (never lower it) |
| 10 | **I sent one customer's reply to the next customer in the queue** (the screen moves on after sending) | if a reply shares almost no words with the question it's sent to, sending needs a second press |
| 11 | Every hand-off draft said "an expert will follow up", but the reader of the draft *is* the expert; I rewrote that line each time | hand-off drafts end with a note `[EXPERT: what to add]`; the app and the API refuse to send it until it's replaced |
| 12 | A "Yes, helpful" tap after the server had stopped changed nothing on screen; no rating was saved | instant on-screen feedback, and "Couldn't save, try again" when saving fails |

Review times in this pilot are not comparable with writing by hand: I was discussing most drafts while reviewing
them (two took 176 s and 267 s). The one reply that went to the wrong customer is the 6 s review of the swan
necklace question. The tester feedback: "I couldn't get information about my shipment" (there is no order system
behind this prototype, which is the obvious next integration), "I would definitely use it", "the answers were clear".

## Note: n8n demo session (same day, after the pilot)

A second, short session tested the n8n → Telegram alerts. All 3 questions in it were sent by me from my own
phone (two browser sessions), so it adds **no** users to this pilot. It is kept apart in
`backups/n8n_demo_2026-12-17/` and is not counted in any number above. It did find two rule gaps
("where is my cargo?", "shows as delivered"); both are fixed (see docs/EVALUATION_REPORT.md, run 3).

## Note: rule fix after the pilot (2026-12-19)

The T01 discount claim went to the expert as a plain hand-off because the keyword rule had "söyledi" (said) and
the tester wrote "söylemişti" (had said); only the model flagged it. The Turkish rules now match verb stems with
their tense and ignore missing Turkish letters, and the same message is flagged by the rules. Details and tests:
docs/EVALUATION_REPORT.md. The numbers above are from the pilot day and are not recomputed.
