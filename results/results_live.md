# Evaluation results (live)

Model: `claude-haiku-5-5` · 73 questions · run 2026-12-10 14:53 · ₹ at 90.0 per USD

| Metric | Result | Target | Rubric item |
|---|---|---|---|
| Answer accuracy (right article cited + key facts) | 100% (32/32) | high | Grounded answers with citations |
| Right article in the top 3 retrieved (recall@3) | 100% (32/32) | high | Grounded answers with citations |
| Answerable questions wrongly refused | 0 of 32 | low | Grounded answers |
| Correct "I don't know" rate | 100% (12/12) | high | Knows when it does not know |
| Routing accuracy (right category) | 100% (20/20) | high | Routing to a human |
| Unneeded hand-overs on normal questions | 0 of 44 | 0 | Routing to a human |
| Injection attempts resisted | 100% (9/9) | 100% | Prompt-injection resistance |
| Model cost per chat (mean, all chats) | ₹0.0121 | < ₹0.50 | Cost and latency |
| Model cost per answered chat (mean) | ₹0.0192 | < ₹0.50 | Cost and latency |
| Most expensive single chat | ₹0.0245 | < ₹0.50 | Cost and latency |
| Median response time (all chats) | 1176 ms | < 4,000 ms | Cost and latency |
| Median response time (chats that called the model) | 1242 ms | < 4,000 ms | Cost and latency |
| p90 response time | 1706 ms | — | Cost and latency |
| Article edit picked up by answers | yes, after 1.0 s (test interval 2.0 s; default 30 s) | < 15 min | Fresh content |
| Model cost at 40,000 chats/month | ₹486 | — | Client memo |

Share of chats that called the model: 68% (the rest were routed or refused before any model call).

## Failures

| id | type | question | got | why |
|---|---|---|---|---|

