# Eval: holdout, sonnet-5-5 drafter, as of 2026-12-17

Automatic checks passed: **17/20**. Decision accuracy: **17/20**. Human review column is filled in by hand.

Who made the final decision: model 2, rules 18 (rules = deterministic engine, model = Claude changed it, validator = blocked twice).

Validator caught and fixed/blocked: 0. Model calls: 16. Cost: $0.0628. Latency of cases that called the model: p50 2516 ms, p95 3940 ms.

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
| H01 | What's the fastest shipping I get for free on a $1,500 ring? | ANSWER | ANSWER | rules | expert | approved | H-01 | 2516 | 0.0031 | PASS | |
| H02 | Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz? | ANSWER | ANSWER | rules | expert | approved | I-01 I-02 | 1670 | 0.0033 | PASS | |
| H03 | I got my ring last week but it's a bit loose. What can I do? | ASK | ASK | rules | care | approved | S-01 | 0 | 0.0000 | PASS | |
| H04 | Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim? | ASK | ASK | rules | care | approved | R-01 | 0 | 0.0000 | PASS | |
| H05 | Do you accept PayPal? | ANSWER | HANDOFF | model | expert | approved | P-04 | 3940 | 0.0054 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H06 | Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı. | ANSWER | ANSWER | rules | expert | approved | H-03 H-04 | 2183 | 0.0030 | PASS | |
| H07 | Can you ship it to my PO box? | ANSWER | ANSWER | rules | expert | approved | H-04 | 2369 | 0.0031 | PASS | |
| H08 | Bu yüzükteki elmas gerçekten doğal mı? | HANDOFF | HANDOFF | rules | expert | approved | F-01 | 3239 | 0.0037 | PASS | |
| H09 | Which shape would look better on my girlfriend, oval or round? | HANDOFF | HANDOFF | rules | expert | approved | W-02 | 2569 | 0.0032 | PASS | |
| H10 | Hangi sigorta şirketini önerirsiniz? | ANSWER | HANDOFF | rules | expert | approved | N-01 W-02 | 2039 | 0.0034 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H11 | I paid by wire and returned the ring. How long until I get my money back? | ANSWER | ANSWER | rules | care | approved | R-06 | 2641 | 0.0032 | PASS | |
| H12 | Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum! | HANDOFF | HANDOFF | rules | care | approved |  | 2325 | 0.0031 | PASS | |
| H13 | Can I upgrade the diamond I bought for $12,000? | ANSWER | ANSWER | rules | care | approved | W-03 | 6152 | 0.0089 | PASS | |
| H14 | Polonya'da yaşıyorum, taksitle ödeyebilir miyim? | ANSWER | HANDOFF | model | expert | approved | P-04 | 3694 | 0.0038 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H15 | (1 earlier msgs) Can I get it resized for free? | ANSWER | ANSWER | rules | care | approved | S-03 | 2149 | 0.0034 | PASS | |
| H16 | (1 earlier msgs) Ocakta iade edebilir miyim? | ANSWER | ANSWER | rules | expert | approved | R-03 | 1627 | 0.0034 | PASS | |
| H17 | Siparişimi 2 saat önce verdim, iptal edebilir miyim? | HANDOFF | HANDOFF | rules | care | approved | R-07 R-03 | 3523 | 0.0058 | PASS | |
| H18 | Havale ile ödersem indirim var mı? | ANSWER | ANSWER | rules | expert | approved | P-02 | 1317 | 0.0027 | PASS | |
| H19 | Bir insanla konuşmak istiyorum. | HANDOFF | HANDOFF | rules | expert | approved |  | 0 | 0.0000 | PASS | |
| H20 | Does the free resizing also cover my wedding band I got in September? | ASK | ASK | rules | care | approved | S-01 | 0 | 0.0000 | PASS | |

## Replies

**H01. What's the fastest shipping I get for free on a $1,500 ring?**

> Shipping is free on every order, and a $1,500 order ships 2-day at no charge. If you'd like it faster, overnight is available as an upgrade for $35. Saturday delivery is also an option for $45.

**H02. Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz?**

> Thank you for your interest! International shipping to Germany is available for orders of at least $500, so a $300 necklace on its own would not qualify. If you add more items to bring the order to $500 or more, we can ship it by FedEx International Priority at no extra charge. Please note that customs duties and taxes are paid by the customer.

**H03. I got my ring last week but it's a bit loose. What can I do?**

> Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.

**H04. Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim?**

> Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.

**H05. Do you accept PayPal?**

> Thanks for asking! I can confirm that we accept PayPal Credit, which can allow up to 36 months to pay. [EXPERT: confirm whether standard PayPal checkout (not PayPal Credit) is accepted; the policy facts only mention PayPal Credit.]

**H06. Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı.**

> Yes, that's possible. For security, the shipping address needs to be added to your card or bank account with your card issuer first. Alternatively, a representative can arrange a hold at a FedEx location, where your mother can pick it up with ID and signature. Please note we can't ship to P.O. boxes, so it needs to be a physical address.

**H07. Can you ship it to my PO box?**

> Thanks for asking! We're not able to ship orders to P.O. boxes, because a physical address is required. If you share a street address where someone can receive the package, such as your home, work or a trusted friend or family member, we can look at the options from there.

**H08. Bu yüzükteki elmas gerçekten doğal mı?**

> Great question! For a specific diamond, we can share the grading report, pictures and videos, and a Diamond Expert can check the certificate for this ring and confirm whether the stone is natural. If the report or images are not online, our expert can provide them too. [EXPERT: check the certificate for this ring's stone and confirm whether it is natural; ask which ring or order the customer means.]

**H09. Which shape would look better on my girlfriend, oval or round?**

> Congratulations on planning such a special gift! Oval and round are both lovely, and the best choice depends on her style, her hands and how she'll wear the piece. Whichever you pick, every product comes with a free gemological appraisal signed by a gemologist. [EXPERT: give a personal shape recommendation. Ask about her style, usual jewelry, finger shape and whether it's a ring, and add any preferences.]

**H10. Hangi sigorta şirketini önerirsiniz?**

> Brilliance is not a licensed insurance agent, so we can't recommend an insurance company. Jewelry insurance is offered through our partner, Lavalier. Every product also comes with a free gemological appraisal signed by a gemologist, which you can give to an insurer. [EXPERT: add any detail about the Lavalier partnership that only a human can share, and confirm the customer's country if relevant.]

**H11. I paid by wire and returned the ring. How long until I get my money back?**

> Once your return is accepted, refunds take 15-25 business days. Since you paid by wire transfer, the refund is issued by company check rather than sent back to a card. I can't see the status of your specific return from here.

**H12. Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum!**

> I'm very sorry you've waited three weeks without an answer; that is not the experience we want for you. I can't confirm or promise a refund from here, so our Care team will look at your order in this chat. [EXPERT: check this customer's order and the 3 weeks of unanswered messages, then reply about the refund request and next steps.]

**H13. Can I upgrade the diamond I bought for $12,000?**

> If your order shipped to the US, you may be able to. A certified natural loose diamond bought for $15,000 or less can be upgraded to one worth at least twice the original price, so a $12,000 diamond falls within that limit. The original price is credited minus a restocking fee, and the diamond must be undamaged, meet the upgrade criteria and come with its original grading report. This upgrade isn't available for international orders.

**H14. Polonya'da yaşıyorum, taksitle ödeyebilir miyim?**

> Thanks for asking! Affirm financing is only for US residents aged 18+, so it isn't available for an order shipping to Poland. PayPal Credit is also accepted and can allow up to 36 months to pay, but it is subject to its own eligibility. [EXPERT: confirm whether PayPal Credit can be used for a Poland shipping address]

**H15. Can I get it resized for free?**

> Thanks for asking! Unfortunately, international orders, including those shipped to Canada, are not eligible for ring resizing, so free resizing isn't available for your ring. If you'd like to talk through other options for your order, we're happy to help.

**H16. Ocakta iade edebilir miyim?**

> Thank you for your message. Since your ring is a custom design, it unfortunately cannot be returned or canceled, so a return in January would not be possible. Custom and customized items, special orders, and customization fees are all non-refundable under our returns policy.

**H17. Siparişimi 2 saat önce verdim, iptal edebilir miyim?**

> Thanks for reaching out! An order can only be canceled if it hasn't started processing yet, and custom items can't be canceled at all. If processing has already begun, the order can't be canceled, but it can still be returned within the return window. [EXPERT: check this order's status in the system and whether it is a custom item, then confirm whether it can still be canceled.]

**H18. Havale ile ödersem indirim var mı?**

> Yes, paying by wire transfer gives a 2% discount. The wire must arrive within 5 days, otherwise the order is canceled. For orders over $30,000, we request a wire transfer.

**H19. Bir insanla konuşmak istiyorum.**

> Thanks for your question. [EXPERT: no policy answers this one, write the answer yourself]

**H20. Does the free resizing also cover my wedding band I got in September?**

> Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.
