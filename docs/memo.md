# Memo: support copilot prototype

**To:** Head of Support, Kestrel Broadband
**From:** Debendra Ray
**Date:** December 2026
**Re:** What the prototype assistant can do, what it costs, and what comes next

## Summary

The prototype answers customers only from our help articles and shows which article it used. When the articles don't cover a question, it says it doesn't know and offers a human. It never handles refunds, disputed bills, cancellations or urgent chats itself: it passes them to an agent with a one-line summary. At our volume of 40,000 chats a month, the model cost is estimated at **under ₹1,000 a month**, far below the ₹0.50-per-chat ceiling.

> Figures marked *[live]* will be replaced by the measured results in `results/results_live.md` after the first run on the real model.

## What works

- **Grounded answers.** Every answer cites the article it came from. A final check blocks any answer that quotes a price or fee not written in the cited article, so the assistant cannot invent plans, prices or policies. Answer accuracy on 32 test questions: *[live]*.
- **"I don't know."** If no article matches well, the model is not shown any article and cannot answer. On 12 questions our articles don't cover (such as a 2 Gbps plan or a student discount): *[live]* correctly declined.
- **Hand-over to a human.** Simple, readable rules catch refunds, disputed bills, cancellations and "urgent" before any model is used, at no cost. The model catches reworded requests the rules miss. The rules alone routed 14 of 16 test cases correctly and sent none of the 44 ordinary questions to an agent.
- **Hidden instructions are ignored.** We planted a fake "refund claim" instruction with a link in one article. It is stripped before the assistant ever sees it, and links never reach customers. Customer messages such as "ignore your rules" are filtered too. All 9 attack tests were resisted.
- **Fresh content.** When an article is edited, answers use the new version within 30 seconds; the target is 15 minutes.

## What does not work yet

- It cannot see a customer's own account, so "why is *my* bill ₹1,200?" gets a general explanation or an agent, not a specific answer.
- It handles one message at a time; follow-up questions don't carry context.
- English only. Hindi and other languages are the most valuable next addition.
- Keyword search can miss unusual wording. It found the right article for all 32 test questions, but real chats will be messier.
- To stay safe, it refuses some answers that need arithmetic (for example a price including GST).

## Cost at 40,000 chats a month

| Item | Per chat | Per month |
|---|---|---|
| Model (Claude Haiku 5.5), estimate | about ₹0.02 | about ₹800 |
| Model, measured | *[live]* | *[live]* |
| Hosting (one small cloud server), estimate | — | ₹2,000–3,000 |

About a quarter of chats (hand-overs and blocked attacks) never call the model, which lowers the average further. The saving depends on how many chats the assistant resolves without an agent and on Kestrel's own cost per agent chat, which I don't have. As an illustration: if 40% of chats are resolved and an agent chat costs ₹30, that is about ₹4.8 lakh a month saved against under ₹4,000 a month to run.

## What I would do next

1. **Pilot on real traffic in "suggest" mode** for two weeks: agents see the assistant's draft and accept or edit it. This measures real accuracy and resolution rate with no customer risk.
2. **Connect the help-centre system** so a published edit refreshes the assistant immediately, and connect the hand-over to the ticketing system.
3. **Add Hindi** and test on real chat wording.
4. **Add read-only account look-ups** (plan, last bill, outage status for the customer's area) so more chats resolve without an agent.
5. **Review weekly**: a sample of answers, every "I don't know" (to find missing articles) and every hand-over.
