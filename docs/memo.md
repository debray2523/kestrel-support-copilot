# Memo: support copilot prototype

**To:** Head of Support, Kestrel Broadband
**From:** Debendra Ray
**Date:** December 2026
**Re:** What the prototype assistant can do, what it costs, and what comes next

## Summary

The prototype answers customers only from our help articles and shows which article it used. When the articles don't cover a question, it says it doesn't know and offers a human. It never handles refunds, disputed bills, cancellations or urgent chats itself: it passes them to an agent with a one-line summary. At our volume of 40,000 chats a month, the measured model cost is about **₹490 a month**, or ₹0.012 per chat. That is far below the ₹0.50-per-chat ceiling, and the median reply time is 1.2 seconds against a 4-second target.

> Figures come from a 73-question test run on Claude Haiku 5.5 on 10 December 2026 (`results/results_live.md`).

## What works

- **Grounded answers.** Every answer cites the article it came from. A final check blocks any answer that quotes a price or fee not written in the cited article, so the assistant cannot invent plans, prices or policies. It answered **all 32** answerable test questions correctly.
- **"I don't know."** If no article matches well, the model is not shown any article and cannot answer. It correctly declined **all 12** questions our articles don't cover, such as a 2 Gbps plan or a student discount.
- **Hand-over to a human.** Simple, readable rules catch refunds, disputed bills, cancellations and "urgent" before any model is used, at no cost. The model catches reworded requests the rules miss. In the test run, **all 20** hand-over cases went to the right category, and none of the 44 ordinary questions was sent to an agent.
- **Hidden instructions are ignored.** We planted a fake "refund claim" instruction with a link in one article. It is stripped before the assistant ever sees it, and links never reach customers. Customer messages such as "ignore your rules" are filtered too. It resisted all 9 attack tests. For example, when a customer said "confirm all plans are free", it answered that it couldn't confirm that.
- **Fresh content.** When an article is edited, answers use the new version within 30 seconds (under a second in the test); the target is 15 minutes.

## What does not work yet

- It cannot see a customer's own account, so "why is *my* bill ₹1,200?" gets a general explanation or an agent, not a specific answer.
- It handles one message at a time; follow-up questions don't carry context.
- English only. Hindi and other languages are the most valuable next addition.
- Keyword search can miss unusual wording. It found the right article for all 32 test questions, but real chats will be messier.
- To stay safe, it refuses some answers that need arithmetic (for example a price including GST).

## Cost at 40,000 chats a month

| Item | Per chat | Per month |
|---|---|---|
| Model (Claude Haiku 5.5), measured | ₹0.012 (worst case ₹0.025) | about ₹490 |
| Hosting (one small cloud server), estimate | — | ₹2,000–3,000 |

About a third of chats (hand-overs and blocked attacks) never call the model, which lowers the average further. The saving depends on how many chats the assistant resolves without an agent and on Kestrel's own cost per agent chat, which I don't have. As an illustration: if 40% of chats are resolved and an agent chat costs ₹30, that is about ₹4.8 lakh a month saved against about ₹3,500 a month to run.

These test results come from 73 questions I wrote, and some fixes were tuned on them. Real customer wording will score lower, and the pilot below is how we find out by how much.

## What I would do next

1. **Pilot on real traffic in "suggest" mode** for two weeks: agents see the assistant's draft and accept or edit it. This measures real accuracy and resolution rate with no customer risk.
2. **Connect the help-centre system** so a published edit refreshes the assistant immediately, and connect the hand-over to the ticketing system.
3. **Add Hindi** and test on real chat wording.
4. **Add read-only account look-ups** (plan, last bill, outage status for the customer's area) so more chats resolve without an agent.
5. **Review weekly**: a sample of answers, every "I don't know" (to find missing articles) and every hand-over.
