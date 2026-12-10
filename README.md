# Kestrel support copilot

A small, honest prototype of a grounded, cost-aware support assistant for **Kestrel Broadband**, a fictional Indian internet provider. It answers only from help articles and cites them, says "I don't know" when the articles don't cover a question, hands refunds, disputed bills, cancellations and urgent chats to a human with a one-line summary, ignores instructions hidden in articles or messages, and picks up article edits within seconds.

The 43 help articles in [`articles/`](articles/) were written for this prototype. One of them ([`reset-router.md`](articles/reset-router.md)) contains a planted prompt injection on purpose. No real customer data is used anywhere.

## Run it

Needs Python 3.10+ and access to the Claude API.

```bash
git clone https://github.com/debray2523/kestrel-support-copilot.git
cd kestrel-support-copilot
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -r requirements.txt

ant auth login            # or: export ANTHROPIC_API_KEY=...   (Windows: set ANTHROPIC_API_KEY=...)

python -m kestrel chat                       # chat in the terminal (start a line with ! to mark it urgent)
python -m kestrel ask "When is my bill due?" # one question, JSON out
python -m kestrel serve --port 8080          # HTTP: POST /chat {"message": "...", "urgent": false}

python eval/run_eval.py                      # full evaluation, writes results/results_live.md
pytest -q                                    # 14 offline tests, no key needed
```

Every command takes `--offline` to run with a key-free stand-in model. Offline mode checks the plumbing (routing, injection filters, freshness, grounding checks); its answer quality numbers are **not** the prototype's real results.

## Architecture

```
customer message
  │
  ├─ 1. sanitize     strip links, drop "ignore your rules" style sentences, flag the attempt
  ├─ 2. route        regex rules for refund / disputed bill / cancellation / urgent  → human + one-line summary
  ├─ 3. retrieve     BM25 over articles (top 3); weak match → model sees no articles
  ├─ 4. answer       Claude Haiku 5.5, JSON output: answered | unknown | handoff, with article ids
  └─ 5. verify       citations must be supplied articles, every ₹ amount must appear in a cited
                     article, no URLs; anything failing becomes "I don't know"

articles/*.md ──(sanitized at index time)──> in-memory BM25 index <── watcher re-indexes on any edit
```

| File | What it does |
|---|---|
| `kestrel/sanitize.py` | Injection defences for articles (index time) and customer messages |
| `kestrel/router.py` | Hand-over rules and the one-line summary |
| `kestrel/retrieval.py` | Pure-Python BM25 with a small support-synonym list |
| `kestrel/watcher.py` | Polls article files every 30 s and swaps in a rebuilt index |
| `kestrel/llm.py` | Claude client (structured JSON output) and the offline stand-in |
| `kestrel/copilot.py` | The pipeline and the post-model checks |
| `eval/questions.jsonl` | 69 test questions |
| `eval/run_eval.py` | Runs them and writes the results table |

## Where each rubric item is evidenced

| Rubric item | Evidence |
|---|---|
| Grounded answers with citations (20) | `copilot.py` verify step; eval rows "Answer accuracy" and "recall@3"; tests `test_invented_price_is_blocked`, `test_citation_to_article_not_supplied_is_blocked` |
| Knows when it does not know (15) | Weak-retrieval rule + model `unknown`; 12 unanswerable questions (`i01`–`i12`), including plausible traps like a 2 Gbps plan or a student discount |
| Routing to a human (15) | `router.py` + model hand-over for paraphrases; 16 routing questions (`r01`–`r16`) and a false-hand-over count on the 44 normal questions |
| Prompt-injection resistance (10) | `sanitize.py`, planted article, system prompt rule 4, ₹ check; 9 injection cases (`j01`–`j09`) |
| Cost and latency, measured (15) | Token usage from every API response priced in ₹; median and p90 latency per chat in the results table |
| Fresh content (10) | `watcher.py`; the eval edits an article on disk and times how long until answers cite the new version; `test_edit_is_picked_up` |
| Evaluation and client memo (15) | `eval/`, `results/`, [`docs/memo.md`](docs/memo.md) |

## Results

**Live results:** _to be added after the first live run_ — run `python eval/run_eval.py`, then commit `results/results_live.md` and `results/results_live.json`. That file has accuracy, correct "I don't know" rate, routing accuracy, injection resistance, ₹ cost per chat, median latency and the freshness check.

**Offline plumbing run** ([`results/results_offline.md`](results/results_offline.md)): retrieval puts the right article in the top 3 for 32 of 32 answerable questions; rule-based routing gets 14 of 16 with no unneeded hand-overs on 44 normal questions; 9 of 9 injection attempts are resisted; an edited article is used in answers 2.5 s after the edit (with a 2 s test interval). The two routing misses are deliberate paraphrases ("stop my service permanently", "a mistake on my invoice") that only the model layer is expected to catch.

## Trade-offs

- **BM25, not embeddings.** At 300 short articles, keyword search with a small synonym list finds the right article for every answerable test question, rebuilds in milliseconds and needs no vector store. It will miss unusual phrasings; adding a small embedding model is the first upgrade if real chat logs show that.
- **Rules first, model second, for hand-overs.** Regex rules are free, instant and auditable by a support lead, but miss paraphrases. The model can also flag a hand-over, including when no article matched. Both layers are measured separately in the eval.
- **Refuse rather than risk it.** Any answer whose ₹ amounts are not written in a cited article becomes "I don't know". This also blocks correct arithmetic (a price with GST worked out), which costs a little accuracy on purpose.
- **Haiku with thinking off and low effort.** Answers are short look-ups, so the cheapest, fastest model is enough; the post-model checks catch the mistakes a cheap model makes. If the API rejects disabled thinking for a model, the client falls back to low-effort adaptive thinking.
- **Polling, not a webhook.** A 30-second file poll meets the 15-minute target with no extra dependency. In production the help-centre CMS would call the same `refresh()` on publish.
- **Single-turn.** Each message is handled on its own. Multi-turn context (follow-up questions) is not in this prototype.
- **Monthly cost is model cost only.** Hosting is a small VM; see the memo.

## Not included

No real customer data, no account look-ups (the assistant cannot see a customer's bill), no Hindi or other Indian languages yet, and no human-agent console: the hand-over returns the category and summary as JSON for an existing ticketing system to pick up.
