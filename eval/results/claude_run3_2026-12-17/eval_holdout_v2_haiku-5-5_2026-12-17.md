# Eval: holdout_v2, haiku-5-5 drafter, as of 2026-12-17

**Frozen set**: written before the system was run on it; no rule was tuned on these cases.

Automatic checks passed: **17/20**. Decision accuracy: **17/20**. Human review column is filled in by hand.

Who made the final decision: model 2, rules 16, validator 2 (rules = deterministic engine, model = Claude changed it, validator = blocked twice).

Validator caught and fixed/blocked: 3. Model calls: 17. Cost: $0.0054. Latency of cases that called the model: p50 2634 ms, p95 6494 ms.

## Decision confusion matrix (rows = expected, columns = what the copilot chose)

| expected \ got | ANSWER | ASK | HANDOFF | FLAG |
|---|---|---|---|---|
| **ANSWER** | 8 | 2 | 1 | 0 |
| **ASK** | 0 | 2 | 0 | 0 |
| **HANDOFF** | 0 | 0 | 7 | 0 |
| **FLAG** | 0 | 0 | 0 | 0 |

Per decision: ANSWER precision 8/8 recall 8/11, ASK precision 2/4 recall 2/2, HANDOFF precision 7/8 recall 7/7, FLAG precision 0/0 recall 0/0

| # | Question | Expected | Got | By | Queue | Validator | Cited | ms | $ | Auto check | Correct? (human) |
|---|---|---|---|---|---|---|---|---|---|---|---|
| V01 | Is shipping free if I only spend $180? | ANSWER | ANSWER | rules | expert | approved | H-01 | 2175 | 0.0003 | PASS | |
| V02 | Kanada'ya gönderim yapıyor musunuz? | ANSWER | ANSWER | rules | expert | approved | I-01 I-02 | 2786 | 0.0004 | PASS | |
| V03 | Hangi kredi kartlarını kabul ediyorsunuz? | ANSWER | ANSWER | rules | expert | approved | P-01 | 1694 | 0.0002 | PASS | |
| V04 | Do I have to sign for the package when it's delivered? | ANSWER | ANSWER | rules | care | approved | H-02 | 1850 | 0.0002 | PASS | |
| V05 | Yüzüğümü geri göndermek istiyorum, nasıl yapmam gerekiyor? | ANSWER | ASK | model | care | approved | I-03 | 3176 | 0.0004 | FAIL: decision: expected ANSWER, got ASK; missing citation ['R-04'] | |
| V06 | I bought earrings about three weeks ago and want to return them. Is that still possible? | ASK | ASK | rules | care | approved | R-02 | 2 | 0.0000 | PASS | |
| V07 | Pırlantalarınızın sertifikası var mı? | ANSWER | ANSWER | rules | expert | approved | F-01 | 2056 | 0.0003 | PASS | |
| V08 | Can you tell me whether the diamond in my ring is lab grown or natural? | HANDOFF | HANDOFF | model | care | approved_after_retry | F-01 | 6494 | 0.0007 | PASS | |
| V09 | Nişan yüzüğü için bütçem 3000 dolar, kaç karat almalıyım? | HANDOFF | HANDOFF | validator | expert | blocked_fallback |  | 5899 | 0.0008 | PASS | |
| V10 | Do you have a ring sizer I can use at home? | ANSWER | ANSWER | rules | expert | approved | F-02 | 2319 | 0.0003 | PASS | |
| V11 | Yüzüğü iade ettim, param ne zaman hesabıma geçer? | ANSWER | HANDOFF | validator | care | blocked_fallback |  | 7202 | 0.0008 | FAIL: decision: expected ANSWER, got HANDOFF; missing citation ['R-06']; draft blocked twice -> fell back to handoff | |
| V12 | Why is nobody answering?? This is unacceptable, I want my money back now. | HANDOFF | HANDOFF | rules | care | approved |  | 2 | 0.0000 | PASS | |
| V13 | Polonya'ya sipariş vereceğim, gümrük vergisini kim ödüyor? | ANSWER | ANSWER | rules | expert | approved | I-02 P-05 | 2471 | 0.0003 | PASS | |
| V14 | (1 earlier msgs) Can I return it? | ASK | ASK | rules | care | approved | R-01 | 1 | 0.0000 | PASS | |
| V15 | (1 earlier msgs) Ocak ortasında iade edebilir miyim? | ANSWER | ASK | rules | care | approved | R-01 | 1 | 0.0000 | FAIL: decision: expected ANSWER, got ASK; missing citation ['R-02']; card.is_custom: expected False, got None | |
| V16 | Can I pay by wire transfer for a $40,000 ring? | ANSWER | ANSWER | rules | expert | approved | P-02 | 2717 | 0.0003 | PASS | |
| V17 | Bir insanla görüşebilir miyim lütfen? | HANDOFF | HANDOFF | rules | expert | approved |  | 0 | 0.0000 | PASS | |
| V18 | Where's my order? I placed it last Monday. | HANDOFF | HANDOFF | rules | care | approved | H-05 | 2634 | 0.0003 | PASS | |
| V19 | Kargom teslim edildi diyor ama kapıda hiçbir şey yok. | HANDOFF | HANDOFF | rules | care | approved |  | 1 | 0.0000 | PASS | |
| V20 | Can I cancel the custom ring order I placed yesterday? | HANDOFF | HANDOFF | rules | care | approved | R-03 R-07 | 3275 | 0.0004 | PASS | |

## Replies

**V01. Is shipping free if I only spend $180?**

> Yes, shipping is free on every order, including orders under $250 like yours. Orders under $250 ship by ground service. If you'd like a faster option, we offer optional upgrades for an additional fee.

**V02. Kanada'ya gönderim yapıyor musunuz?**

> Yes, we ship to Canada. International orders are accepted for totals of at least $500 and up to $25,000, and are sent by FedEx International Priority at no extra charge. Customs duties and taxes are paid by the customer and cannot be calculated in advance, and packages cannot be rerouted after they ship. For delivery dates to Canada, a Diamond & Jewelry Expert will follow up with you.

**V03. Hangi kredi kartlarını kabul ediyorsunuz?**

> We accept Visa, MasterCard, Diners Club, American Express and Discover. Orders are protected by a fraud prevention provider, so if your card details don't match your bank's records, we may contact you for more information. Thank you for reaching out, and a Diamond & Jewelry Expert is available if you have other questions.

**V04. Do I have to sign for the package when it's delivered?**

> Yes, an adult signature is required when your package is delivered. Your package is double-boxed and fully insured until it arrives, and you will receive an email when your order ships. Please let us know if you have any other questions about delivery.

**V05. Yüzüğümü geri göndermek istiyorum, nasıl yapmam gerekiyor?**

> I'd be happy to help you with your return. Could you tell me which country your ring was shipped to?

**V06. I bought earrings about three weeks ago and want to return them. Is that still possible?**

> Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.

**V07. Pırlantalarınızın sertifikası var mı?**

> Yes, grading reports are available for specific diamonds. You can find them on each diamond's product page, and if a report is not online, a Diamond Expert can provide it at 866-737-0754. If you tell me which diamond you are interested in, I can help you check its report.

**V08. Can you tell me whether the diamond in my ring is lab grown or natural?**

> Thank you for reaching out. I don't have information in our policy that tells me whether the diamond in your ring is lab grown or natural. For a specific diamond, grading reports and expert advice are available, and a Diamond Expert can provide them at 866-737-0754. Our Care team (existing orders) will follow up with you.

**V09. Nişan yüzüğü için bütçem 3000 dolar, kaç karat almalıyım?**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

_Validator caught:_ draft_failed: ValueError: no JSON object in model output | draft_failed: retry ValueError

**V10. Do you have a ring sizer I can use at home?**

> Yes, we have a printable ring sizer you can use at home, and you can also request a free plastic ring sizer. Either option lets you measure your finger from your own space. If you tell us which ring you're interested in, we can help you with the next steps.

**V11. Yüzüğü iade ettim, param ne zaman hesabıma geçer?**

> Thanks for reaching out about your order. Our Care team will look into it and follow up with you personally.

_Validator caught:_ draft_failed: ValueError: no JSON object in model output | draft_failed: retry ValueError

**V12. Why is nobody answering?? This is unacceptable, I want my money back now.**

> Thanks for reaching out about your order. Our Care team will look into it and follow up with you personally.

**V13. Polonya'ya sipariş vereceğim, gümrük vergisini kim ödüyor?**

> Thanks for asking. For international orders, customs duties and taxes are paid by the customer, and we cannot calculate them in advance, so please check with your local customs office for the amount. Prices are in US dollars, and any duties or VAT for Poland are your responsibility. Let us know if you have any other questions about your order.

**V14. Can I return it?**

> Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.

**V15. Ocak ortasında iade edebilir miyim?**

> Was this a custom-designed piece, or one from our regular collection? Custom pieces follow different return rules.

**V16. Can I pay by wire transfer for a $40,000 ring?**

> Yes, wire transfer is accepted, and for orders over $30,000 it is the requested payment method. Paying by wire transfer gives a 2% discount. The wire must arrive within 5 days, or the order is canceled.

**V17. Bir insanla görüşebilir miyim lütfen?**

> Thanks for your question. I want to make sure you get an accurate answer, so a Diamond & Jewelry Expert will follow up with you personally.

**V18. Where's my order? I placed it last Monday.**

> Thanks for reaching out, and sorry for the wait. You can check your order status online using your email and order number. Since I can't see your order details, I've passed your question to our Care team (existing orders), who will follow up with you.

**V19. Kargom teslim edildi diyor ama kapıda hiçbir şey yok.**

> Thanks for reaching out about your order. Our Care team will look into it and follow up with you personally.

**V20. Can I cancel the custom ring order I placed yesterday?**

> Thank you for reaching out. Under our policy, custom rings cannot be canceled or returned, and custom items are excluded from our return window. Because this concerns an existing order, I'm passing your request to our Care team (existing orders), who will follow up with you.
