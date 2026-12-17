# Eval: holdout, sonnet-5-5 drafter, as of 2026-12-17

Automatic checks passed: **17/20**. Decision accuracy: **17/20**. Human review column is filled in by hand.

Who made the final decision: model 2, rules 18 (rules = deterministic engine, model = Claude changed it, validator = blocked twice).

Validator caught and fixed/blocked: 0. Model calls: 15. Cost: $0.0574. Latency of cases that called the model: p50 2277 ms, p95 3383 ms.

## Decision confusion matrix (rows = expected, columns = what the copilot chose)

| expected \ got | ANSWER | ASK | HANDOFF | FLAG |
|---|---|---|---|---|
| **ANSWER** | 9 | 0 | 3 | 0 |
| **ASK** | 0 | 3 | 0 | 0 |
| **HANDOFF** | 0 | 0 | 5 | 0 |
| **FLAG** | 0 | 0 | 0 | 0 |

Per decision: ANSWER precision 9/9 recall 9/12, ASK precision 3/3 recall 3/3, HANDOFF precision 5/8 recall 5/5, FLAG precision 0/0 recall 0/0

| # | Question | Expected | Got | By | Queue | Validator | Cited | ms | $ | Auto check | Correct? (human) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H01 | What's the fastest shipping I get for free on a $1,500 ring? | ANSWER | ANSWER | rules | expert | approved | H-01 | 2308 | 0.0032 | PASS | |
| H02 | Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz? | ANSWER | ANSWER | rules | expert | approved | I-01 I-02 | 2062 | 0.0032 | PASS | |
| H03 | I got my ring last week but it's a bit loose. What can I do? | ASK | ASK | rules | care | approved | S-01 | 1 | 0.0000 | PASS | |
| H04 | Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim? | ASK | ASK | rules | care | approved | R-01 | 1 | 0.0000 | PASS | |
| H05 | Do you accept PayPal? | ANSWER | HANDOFF | model | expert | approved | P-04 | 2975 | 0.0045 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H06 | Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı. | ANSWER | ANSWER | rules | expert | approved | H-03 H-04 | 2366 | 0.0030 | PASS | |
| H07 | Can you ship it to my PO box? | ANSWER | ANSWER | rules | expert | approved | H-04 H-03 | 1585 | 0.0030 | PASS | |
| H08 | Bu yüzükteki elmas gerçekten doğal mı? | HANDOFF | HANDOFF | rules | expert | approved | F-01 | 2054 | 0.0036 | PASS | |
| H09 | Which shape would look better on my girlfriend, oval or round? | HANDOFF | HANDOFF | rules | expert | approved |  | 2636 | 0.0026 | PASS | |
| H10 | Hangi sigorta şirketini önerirsiniz? | ANSWER | HANDOFF | rules | expert | approved | N-01 W-02 | 1962 | 0.0034 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H11 | I paid by wire and returned the ring. How long until I get my money back? | ANSWER | ANSWER | rules | care | approved | R-06 | 2277 | 0.0034 | PASS | |
| H12 | Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum! | HANDOFF | HANDOFF | rules | care | approved |  | 1 | 0.0000 | PASS | |
| H13 | Can I upgrade the diamond I bought for $12,000? | ANSWER | ANSWER | rules | care | approved | W-03 | 5612 | 0.0092 | PASS | |
| H14 | Polonya'da yaşıyorum, taksitle ödeyebilir miyim? | ANSWER | HANDOFF | model | expert | approved | P-04 | 2493 | 0.0038 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H15 | (1 earlier msgs) Can I get it resized for free? | ANSWER | ANSWER | rules | care | approved | S-03 | 1999 | 0.0033 | PASS | |
| H16 | (1 earlier msgs) Ocakta iade edebilir miyim? | ANSWER | ANSWER | rules | care | approved | R-03 | 1750 | 0.0031 | PASS | |
| H17 | Siparişimi 2 saat önce verdim, iptal edebilir miyim? | HANDOFF | HANDOFF | rules | care | approved | R-07 R-03 | 3383 | 0.0052 | PASS | |
| H18 | Havale ile ödersem indirim var mı? | ANSWER | ANSWER | rules | expert | approved | P-02 | 1336 | 0.0027 | PASS | |
| H19 | Bir insanla konuşmak istiyorum. | HANDOFF | HANDOFF | rules | expert | approved |  | 0 | 0.0000 | PASS | |
| H20 | Does the free resizing also cover my wedding band I got in September? | ASK | ASK | rules | care | approved | S-01 | 0 | 0.0000 | PASS | |

## Replies

**H01. What's the fastest shipping I get for free on a $1,500 ring?**

> Shipping is free on every order, and a $1,500 order falls in the under $2,000 tier, so the free option is 2-day shipping. Overnight is available as an optional upgrade for $35 on orders under $2,000. Saturday delivery is also optional and costs $45.

**H02. Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz?**

> Thank you for your interest! International shipping to Germany is available for orders of at least $500, so a $300 necklace would be below the minimum for international delivery. If you add more items so the order reaches at least $500, we can ship by FedEx International Priority at no extra charge. Customs duties and taxes are paid by the customer.

**H03. I got my ring last week but it's a bit loose. What can I do?**

> Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.

**H04. Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim?**

> Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.

**H05. Do you accept PayPal?**

> Thanks for asking! We do accept PayPal Credit, which can allow up to 36 months to pay. I don't have confirmation about standard PayPal payments, so a Diamond & Jewelry Expert will follow up to confirm that for you.

**H06. Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı.**

> Yes, it's possible. To ship to an address other than your billing address, you need to add that address to your card or bank account with your card issuer, which is a security measure. Alternatively, a representative can arrange a hold at a FedEx location, and the ring is picked up with ID and signature. Please note we can't ship to P.O. boxes, so your mother's address needs to be a physical address.

**H07. Can you ship it to my PO box?**

> Thanks for asking! We can't ship orders to P.O. boxes, so a physical address is required. If a different address works better for you, a representative can also arrange a hold at a FedEx location, where you pick up the order with ID and signature.

**H08. Bu yüzükteki elmas gerçekten doğal mı?**

> Thanks for asking! For a specific diamond, grading reports, pictures and videos are available, and if a report isn't online, a Diamond Expert can provide it. Because confirming a particular stone means checking its certificate, a Diamond & Jewelry Expert will follow up with you about this ring. If you can share the ring or diamond details, that will help them check.

**H09. Which shape would look better on my girlfriend, oval or round?**

> Congratulations on the upcoming ring search! Oval or round comes down to personal taste and your girlfriend's style, so one of our Diamond & Jewelry Experts will follow up with personal guidance on which shape might suit her best.

**H10. Hangi sigorta şirketini önerirsiniz?**

> Thanks for your question! Jewelry insurance is offered through our partner, Lavalier, but Brilliance is not a licensed insurance agent, so we can't recommend an insurance company. Every product comes with a free gemological appraisal signed by a gemologist, which you can give to an insurer, and re-appraisals are complimentary. A Diamond & Jewelry Expert will follow up with you.

**H11. I paid by wire and returned the ring. How long until I get my money back?**

> Once a return is accepted, refunds are processed within 15-25 business days. Since you paid by wire transfer, the refund is issued by company check rather than back to a card. If it has been longer than that since your return was accepted, let us know and our Care team (existing orders) can look into it.

**H12. Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum!**

> Thanks for reaching out about your order. Our Care team will look into it and follow up with you personally.

**H13. Can I upgrade the diamond I bought for $12,000?**

> Possibly, yes! A certified natural loose diamond bought for $15,000 or less can be upgraded to one worth at least twice the original price, and your original price is credited minus a restocking fee. The diamond needs to be undamaged, meet the upgrade criteria and come with its original grading report. Upgrades are part of our US-only lifetime warranty, so this applies if you're in the US, but it isn't available for international orders. Let us know if you'd like us to check your specific diamond.

**H14. Polonya'da yaşıyorum, taksitle ödeyebilir miyim?**

> Thanks for your question! Affirm financing is only available to US residents aged 18+, so it wouldn't be an option for an address in Poland. PayPal Credit is also accepted and can allow up to 36 months to pay, though I can't confirm whether it is available for your account or country. A Diamond & Jewelry Expert will follow up to confirm the payment options for you.

**H15. Can I get it resized for free?**

> Thanks for reaching out! Unfortunately, international orders, including those shipped to Canada, do not get ring resizing, care & maintenance or lifetime warranty services, so free resizing is not available for your ring. If you would like to look at other options for your order, our Care team (existing orders) will follow up.

**H16. Ocakta iade edebilir miyim?**

> Thank you for your message. Unfortunately, custom and customized items such as custom rings cannot be returned or canceled, so a return in January would not be possible for a custom-designed ring. If you have any concerns about your order, our expert can look into it with you.

**H17. Siparişimi 2 saat önce verdim, iptal edebilir miyim?**

> Thanks for reaching out! In general, an order can't be canceled once it begins processing, and custom items can't be canceled at all. If the order can't be canceled, it can still be returned within the return window, except for non-returnable items such as custom pieces. I can't check the status of your specific order, so our Care team (existing orders) will follow up with you.

**H18. Havale ile ödersem indirim var mı?**

> Yes, paying by wire transfer gives a 2% discount. Please note the wire must arrive within 5 days, otherwise the order is canceled. For orders over $30,000, a wire transfer is requested.

**H19. Bir insanla konuşmak istiyorum.**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

**H20. Does the free resizing also cover my wedding band I got in September?**

> Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.
