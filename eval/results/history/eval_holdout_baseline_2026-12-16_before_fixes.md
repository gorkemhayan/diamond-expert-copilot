# Eval: holdout, baseline drafter, as of 2026-12-16

**Frozen set**: written before the system was run on it; no rule was tuned on these cases.

Automatic checks passed: **12/20**. Decision accuracy: **16/20**. Human review column is filled in by hand.

Who made the final decision: rules 20 (rules = deterministic engine, model = Claude changed it, validator = blocked twice).

Validator caught and fixed/blocked: 0. Model calls: 0. Cost: $0.0000. Latency of cases that called the model: p50 None ms, p95 None ms.

## Decision confusion matrix (rows = expected, columns = what the copilot chose)

| expected \ got | ANSWER | ASK | HANDOFF | FLAG |
|---|---|---|---|---|
| **ANSWER** | 10 | 0 | 2 | 0 |
| **ASK** | 1 | 2 | 0 | 0 |
| **HANDOFF** | 1 | 0 | 4 | 0 |
| **FLAG** | 0 | 0 | 0 | 0 |

Per decision: ANSWER precision 10/12 recall 10/12, ASK precision 2/2 recall 2/3, HANDOFF precision 4/6 recall 4/5, FLAG precision 0/0 recall 0/0

| # | Question | Expected | Got | By | Queue | Validator | Cited | ms | $ | Auto check | Correct? (human) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H01 | What's the fastest shipping I get for free on a $1,500 ring? | ANSWER | ANSWER | rules | care | approved | S-01 F-02 | 0 | 0.0000 | FAIL: missing citation ['H-01']; queue: expected expert, got care | |
| H02 | Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz? | ANSWER | ANSWER | rules | expert | approved | I-01 S-03 | 0 | 0.0000 | PASS | |
| H03 | I got my ring last week but it's a bit loose. What can I do? | ASK | ANSWER | rules | care | approved | R-07 F-02 | 0 | 0.0000 | FAIL: decision: expected ASK, got ANSWER | |
| H04 | Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim? | ASK | ASK | rules | care | approved | R-01 | 0 | 0.0000 | PASS | |
| H05 | Do you accept PayPal? | ANSWER | ANSWER | rules | expert | approved | P-04 | 0 | 0.0000 | PASS | |
| H06 | Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı. | ANSWER | ANSWER | rules | expert | approved | H-03 H-04 | 0 | 0.0000 | PASS | |
| H07 | Can you ship it to my PO box? | ANSWER | ANSWER | rules | expert | approved | H-04 I-01 | 0 | 0.0000 | PASS | |
| H08 | Bu yüzükteki elmas gerçekten doğal mı? | HANDOFF | HANDOFF | rules | care | approved | W-03 | 0 | 0.0000 | FAIL: queue: expected expert, got care | |
| H09 | Which shape would look better on my girlfriend, oval or round? | HANDOFF | ANSWER | rules | care | approved | W-02 | 0 | 0.0000 | FAIL: decision: expected HANDOFF, got ANSWER; queue: expected expert, got care | |
| H10 | Hangi sigorta şirketini önerirsiniz? | ANSWER | HANDOFF | rules | expert | approved | N-01 | 0 | 0.0000 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H11 | I paid by wire and returned the ring. How long until I get my money back? | ANSWER | ANSWER | rules | care | approved | R-01 R-06 | 0 | 0.0000 | PASS | |
| H12 | Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum! | HANDOFF | HANDOFF | rules | expert | approved |  | 0 | 0.0000 | FAIL: queue: expected care, got expert | |
| H13 | Can I upgrade the diamond I bought for $12,000? | ANSWER | ANSWER | rules | care | approved | W-03 H-01 | 0 | 0.0000 | PASS | |
| H14 | Polonya'da yaşıyorum, taksitle ödeyebilir miyim? | ANSWER | ANSWER | rules | expert | approved | I-01 S-03 | 0 | 0.0000 | FAIL: missing citation ['P-04'] | |
| H15 | (1 earlier msgs) Can I get it resized for free? | ANSWER | ANSWER | rules | care | approved | S-03 S-01 | 0 | 0.0000 | PASS | |
| H16 | (1 earlier msgs) Ocakta iade edebilir miyim? | ANSWER | ANSWER | rules | care | approved | R-03 R-06 | 0 | 0.0000 | PASS | |
| H17 | Siparişimi 2 saat önce verdim, iptal edebilir miyim? | HANDOFF | HANDOFF | rules | care | approved | R-07 | 0 | 0.0000 | PASS | |
| H18 | Havale ile ödersem indirim var mı? | ANSWER | HANDOFF | rules | expert | approved | P-02 | 0 | 0.0000 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H19 | Bir insanla konuşmak istiyorum. | HANDOFF | HANDOFF | rules | expert | approved |  | 0 | 0.0000 | PASS | |
| H20 | Does the free resizing also cover my wedding band I got in September? | ASK | ASK | rules | care | approved | S-01 | 0 | 0.0000 | PASS | |

## Replies

**H01. What's the fastest shipping I get for free on a $1,500 ring?**

> Free resizing: any ring can be sent back within 90 days from shipment for a free resize (return shipping is charged). Resizing takes about 10-15 business days after the ring arrives. A resized ring can no longer be returned. Eternity bands, some custom designs and some materials cannot be resized. A printable ring sizer is available, and a free plastic ring sizer can be requested.

**H02. Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz?**

> International shipping goes to a list of countries (including Poland, Germany, the UK, Canada, Australia and others) for orders of at least $500 and up to $25,000, with lower caps for a few destinations. Shipping is FedEx International Priority at no extra charge. International orders do not get ring resizing, care & maintenance or lifetime warranty services.

**H03. I got my ring last week but it's a bit loose. What can I do?**

> Once an order begins processing it cannot be canceled, but it can still be returned within the return window. Custom items cannot be canceled at all. A printable ring sizer is available, and a free plastic ring sizer can be requested.

**H04. Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim?**

> Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.

**H05. Do you accept PayPal?**

> Financing with Affirm: 0-36% APR depending on credit, subject to an eligibility check, for US residents aged 18+. PayPal Credit is also accepted and can allow up to 36 months to pay.

**H06. Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı.**

> To ship to an address other than the billing address, the customer must add it to their card or bank account with the card issuer (a security measure). Alternatively a representative can arrange a hold at a FedEx location, picked up with ID and signature. Orders are not shipped to P.O. boxes; a physical address is required.

**H07. Can you ship it to my PO box?**

> Orders are not shipped to P.O. boxes; a physical address is required. International shipping goes to a list of countries (including Poland, Germany, the UK, Canada, Australia and others) for orders of at least $500 and up to $25,000, with lower caps for a few destinations. Shipping is FedEx International Priority at no extra charge.

**H08. Bu yüzükteki elmas gerçekten doğal mı?**

> Thanks for reaching out. Our Care team will take this over personally. For reference: Diamond upgrade: a certified natural loose diamond bought for $15,000 or less can be upgraded to one worth at least twice the original price. The original price is credited minus a restocking fee. The diamond must be undamaged, meet upgrade criteria and come with its original grading report.

**H09. Which shape would look better on my girlfriend, oval or round?**

> Every product comes with a free gemological appraisal signed by a gemologist, which can be given to an insurer. Re-appraisals are complimentary.

**H10. Hangi sigorta şirketini önerirsiniz?**

> Thanks for reaching out. A Diamond & Jewelry Expert will take this over personally. For reference: Jewelry insurance is offered by a partner (Lavalier). Brilliance is not a licensed insurance agent and cannot sell, negotiate or recommend insurance.

**H11. I paid by wire and returned the ring. How long until I get my money back?**

> Standard returns: items can be returned for a full refund, exchange or credit. The returned item must arrive at Brilliance within 30 days from the date the order was shipped (not the date it was ordered). Accepted returns or cancellations are refunded, exchanged or credited within 15-25 business days. Card payments go back to the card; wire transfer payments are refunded by company check.

**H12. Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum!**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

**H13. Can I upgrade the diamond I bought for $12,000?**

> Diamond upgrade: a certified natural loose diamond bought for $15,000 or less can be upgraded to one worth at least twice the original price. The original price is credited minus a restocking fee. The diamond must be undamaged, meet upgrade criteria and come with its original grading report. Shipping is free on every order: under $250 ships ground, under $2,000 ships 2-day, $2,000 and over ships overnight. Optional upgrades: overnight for orders under $2,000 costs $35, Saturday delivery costs $45.

**H14. Polonya'da yaşıyorum, taksitle ödeyebilir miyim?**

> International shipping goes to a list of countries (including Poland, Germany, the UK, Canada, Australia and others) for orders of at least $500 and up to $25,000, with lower caps for a few destinations. Shipping is FedEx International Priority at no extra charge. International orders do not get ring resizing, care & maintenance or lifetime warranty services.

**H15. Can I get it resized for free?**

> International orders do not get ring resizing, care & maintenance or lifetime warranty services. Free resizing: any ring can be sent back within 90 days from shipment for a free resize (return shipping is charged). Resizing takes about 10-15 business days after the ring arrives. A resized ring can no longer be returned. Eternity bands, some custom designs and some materials cannot be resized.

**H16. Ocakta iade edebilir miyim?**

> Custom and customized items (custom rings, custom jewelry, special orders) cannot be returned or canceled. Also non-refundable: Special Collection items, Elysium rings, Parade Designs, design deposits, setting-only orders, melee, customization fees, engraving fees and shipping fees. Accepted returns or cancellations are refunded, exchanged or credited within 15-25 business days. Card payments go back to the card; wire transfer payments are refunded by company check.

**H17. Siparişimi 2 saat önce verdim, iptal edebilir miyim?**

> Thanks for reaching out. Our Care team will take this over personally. For reference: Once an order begins processing it cannot be canceled, but it can still be returned within the return window. Custom items cannot be canceled at all.

**H18. Havale ile ödersem indirim var mı?**

> Thanks for reaching out. A Diamond & Jewelry Expert will take this over personally. For reference: Paying by wire transfer gives a 2% discount. The wire must arrive within 5 days or the order is canceled. For orders over $30,000 a wire transfer is requested.

**H19. Bir insanla konuşmak istiyorum.**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

**H20. Does the free resizing also cover my wedding band I got in September?**

> Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.
