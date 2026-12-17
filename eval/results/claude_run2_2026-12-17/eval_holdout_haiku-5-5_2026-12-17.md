# Eval: holdout, haiku-5-5 drafter, as of 2026-12-17

Automatic checks passed: **14/20**. Decision accuracy: **14/20**. Human review column is filled in by hand.

Who made the final decision: rules 15, validator 5 (rules = deterministic engine, model = Claude changed it, validator = blocked twice).

Validator caught and fixed/blocked: 5. Model calls: 20. Cost: $0.0066. Latency of cases that called the model: p50 2678 ms, p95 6987 ms.

## Decision confusion matrix (rows = expected, columns = what the copilot chose)

| expected \ got | ANSWER | ASK | HANDOFF | FLAG |
|---|---|---|---|---|
| **ANSWER** | 6 | 0 | 6 | 0 |
| **ASK** | 0 | 3 | 0 | 0 |
| **HANDOFF** | 0 | 0 | 5 | 0 |
| **FLAG** | 0 | 0 | 0 | 0 |

Per decision: ANSWER precision 6/6 recall 6/12, ASK precision 3/3 recall 3/3, HANDOFF precision 5/11 recall 5/5, FLAG precision 0/0 recall 0/0

| # | Question | Expected | Got | By | Queue | Validator | Cited | ms | $ | Auto check | Correct? (human) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| H01 | What's the fastest shipping I get for free on a $1,500 ring? | ANSWER | ANSWER | rules | expert | approved | H-01 | 2428 | 0.0003 | PASS | |
| H02 | Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz? | ANSWER | HANDOFF | validator | expert | blocked_fallback |  | 6178 | 0.0007 | FAIL: decision: expected ANSWER, got HANDOFF; missing citation ['I-01']; draft blocked twice -> fell back to handoff | |
| H03 | I got my ring last week but it's a bit loose. What can I do? | ASK | ASK | rules | care | approved | S-01 | 1 | 0.0000 | PASS | |
| H04 | Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim? | ASK | ASK | rules | care | approved | R-01 | 1 | 0.0000 | PASS | |
| H05 | Do you accept PayPal? | ANSWER | HANDOFF | validator | expert | blocked_fallback |  | 6408 | 0.0007 | FAIL: decision: expected ANSWER, got HANDOFF; missing citation ['P-04']; draft blocked twice -> fell back to handoff | |
| H06 | Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı. | ANSWER | HANDOFF | validator | expert | blocked_fallback |  | 7014 | 0.0007 | FAIL: decision: expected ANSWER, got HANDOFF; missing citation ['H-03']; draft blocked twice -> fell back to handoff | |
| H07 | Can you ship it to my PO box? | ANSWER | ANSWER | rules | expert | approved | H-04 H-03 | 2634 | 0.0003 | PASS | |
| H08 | Bu yüzükteki elmas gerçekten doğal mı? | HANDOFF | HANDOFF | rules | expert | approved | F-01 | 2036 | 0.0003 | PASS | |
| H09 | Which shape would look better on my girlfriend, oval or round? | HANDOFF | HANDOFF | rules | expert | approved |  | 2230 | 0.0002 | PASS | |
| H10 | Hangi sigorta şirketini önerirsiniz? | ANSWER | HANDOFF | rules | expert | approved | N-01 W-02 | 2371 | 0.0003 | FAIL: decision: expected ANSWER, got HANDOFF | |
| H11 | I paid by wire and returned the ring. How long until I get my money back? | ANSWER | ANSWER | rules | care | approved | R-06 | 2699 | 0.0003 | PASS | |
| H12 | Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum! | HANDOFF | HANDOFF | rules | care | approved |  | 1 | 0.0000 | PASS | |
| H13 | Can I upgrade the diamond I bought for $12,000? | ANSWER | HANDOFF | validator | care | blocked_fallback |  | 6715 | 0.0008 | FAIL: decision: expected ANSWER, got HANDOFF; missing citation ['W-03']; draft blocked twice -> fell back to handoff | |
| H14 | Polonya'da yaşıyorum, taksitle ödeyebilir miyim? | ANSWER | HANDOFF | validator | expert | blocked_fallback |  | 6987 | 0.0008 | FAIL: decision: expected ANSWER, got HANDOFF; missing citation ['P-04']; draft blocked twice -> fell back to handoff | |
| H15 | (1 earlier msgs) Can I get it resized for free? | ANSWER | ANSWER | rules | care | approved | S-03 | 2583 | 0.0003 | PASS | |
| H16 | (1 earlier msgs) Ocakta iade edebilir miyim? | ANSWER | ANSWER | rules | care | approved | R-03 | 2678 | 0.0004 | PASS | |
| H17 | Siparişimi 2 saat önce verdim, iptal edebilir miyim? | HANDOFF | HANDOFF | rules | care | approved | R-07 R-03 | 2721 | 0.0003 | PASS | |
| H18 | Havale ile ödersem indirim var mı? | ANSWER | ANSWER | rules | expert | approved | P-02 | 1804 | 0.0002 | PASS | |
| H19 | Bir insanla konuşmak istiyorum. | HANDOFF | HANDOFF | rules | expert | approved |  | 0 | 0.0000 | PASS | |
| H20 | Does the free resizing also cover my wedding band I got in September? | ASK | ASK | rules | care | approved | S-01 | 2 | 0.0000 | PASS | |

## Replies

**H01. What's the fastest shipping I get for free on a $1,500 ring?**

> For a $1,500 ring, the free shipping option is 2-day delivery, since orders under $2,000 ship 2-day at no cost. If you need it faster, overnight shipping is available for orders under $2,000 as an upgrade for $35. Let me know if you'd like help choosing between the two options.

**H02. Almanya'ya 300 dolarlık bir kolye gönderebilir misiniz?**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

_Validator caught:_ draft_failed: ValueError: no JSON object in model output | draft_failed: retry ValueError

**H03. I got my ring last week but it's a bit loose. What can I do?**

> Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.

**H04. Bir yüzük aldım ama nişanlım beğenmedi, iade edebilir miyim?**

> Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.

**H05. Do you accept PayPal?**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

_Validator caught:_ draft_failed: ValueError: no JSON object in model output | draft_failed: retry ValueError

**H06. Yüzüğü annemin adresine gönderebilir misiniz? Fatura adresim farklı.**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

_Validator caught:_ draft_failed: ValueError: no JSON object in model output | draft_failed: retry ValueError

**H07. Can you ship it to my PO box?**

> Unfortunately, we don't ship to P.O. boxes, so a physical street address is required for delivery. If you'd like to use a different address from your billing address, it needs to be added to your card or bank account with your card issuer first, as a security measure. A Diamond & Jewelry Expert can also explain the FedEx hold option if that suits you better.

**H08. Bu yüzükteki elmas gerçekten doğal mı?**

> Thank you for your question about the diamond in this ring. For a specific diamond, grading reports are available, and if a report is not online, a Diamond Expert can provide it at 866-737-0754. A Diamond & Jewelry Expert will follow up with you to confirm whether the stone is natural.

**H09. Which shape would look better on my girlfriend, oval or round?**

> Thanks for reaching out! Choosing between oval and round is a personal style decision, and I don't have guidance on that in our policy. A Diamond & Jewelry Expert will follow up to help you find the right shape for your girlfriend.

**H10. Hangi sigorta şirketini önerirsiniz?**

> Thanks for reaching out! Brilliance is not a licensed insurance agent, so we cannot recommend an insurance company. Jewelry insurance is offered through our partner, Lavalier. Every product also comes with a free gemological appraisal signed by a gemologist, which you can give to any insurer. A Diamond & Jewelry Expert will follow up with you shortly.

**H11. I paid by wire and returned the ring. How long until I get my money back?**

> Thanks for returning your ring. Accepted returns are refunded within 15-25 business days. Because you paid by wire transfer, your refund will be sent by company check.

**H12. Rezalet! 3 haftadır kimse cevap vermiyor, paramı geri istiyorum!**

> Thanks for reaching out about your order. Our Care team will look into it and follow up with you personally.

**H13. Can I upgrade the diamond I bought for $12,000?**

> Thanks for reaching out about your order. Our Care team will look into it and follow up with you personally.

_Validator caught:_ draft_failed: ValueError: no JSON object in model output | draft_failed: retry ValueError

**H14. Polonya'da yaşıyorum, taksitle ödeyebilir miyim?**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

_Validator caught:_ draft_failed: ValueError: no JSON object in model output | draft_failed: retry ValueError

**H15. Can I get it resized for free?**

> Thank you for reaching out. Unfortunately, ring resizing is not available for international orders, so we can't offer a free resize for a ring shipped to Canada. I'm sorry for the disappointment. Is there anything else I can help you with?

**H16. Ocakta iade edebilir miyim?**

> Thank you for reaching out. Unfortunately, custom and customized items, including custom rings, cannot be returned or canceled, so returning your ring in January is not possible. Design deposits, customization fees and engraving fees are also non-refundable. Please let us know if you have any other questions about your order.

**H17. Siparişimi 2 saat önce verdim, iptal edebilir miyim?**

> Thanks for reaching out. Our policy is that once an order begins processing it cannot be canceled, and custom items cannot be canceled at all. Checking the status of your specific order needs access to our order system, so our Care team (existing orders) will follow up with you.

**H18. Havale ile ödersem indirim var mı?**

> Yes, paying by wire transfer gives you a 2% discount on your order. The wire must arrive within 5 days, or the order will be canceled. For orders over $30,000, a wire transfer is requested.

**H19. Bir insanla konuşmak istiyorum.**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

**H20. Does the free resizing also cover my wedding band I got in September?**

> Which country do you live in? Some services, like resizing and the lifetime warranty, depend on it.
