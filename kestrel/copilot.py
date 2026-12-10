"""The pipeline: clean -> route -> retrieve -> (maybe) model -> verify -> reply."""
import re
import time
from dataclasses import dataclass, field, asdict

from . import config
from .retrieval import BM25Index
from .router import Handoff, route, summarise
from .sanitize import URL_RE, clean_message

IDK = ("I'm sorry, I don't know the answer to that from our help articles. "
       "Would you like me to connect you with a Kestrel support agent?")
HANDOFF = "I'm connecting you with a Kestrel support specialist who can help with this. They will have the details of your request."
DECLINE = ("I can only help with questions about your Kestrel broadband service. "
           "Would you like me to connect you with a support agent?")
# "Rs"/"INR" must be whole words (so "hours, 4" is not read as Rs 4), and an amount
# must start with a digit (so "₹," or "Rs." alone is not an amount).
MONEY_RE = re.compile(r"(?:₹|\brs\b\.?|\binr\b)\s?(\d[\d,]*(?:\.\d+)?)", re.I)


@dataclass
class Reply:
    status: str                       # answered | unknown | handoff
    text: str
    citations: list[dict] = field(default_factory=list)
    handoff: dict | None = None
    reason: str = ""                  # why we ended up here (for logs and the eval)
    input_tokens: int = 0
    output_tokens: int = 0
    cost_inr: float = 0.0
    latency_ms: float = 0.0
    model_called: bool = False
    injection_flag: bool = False
    index_version: int = 0

    def to_dict(self):
        return asdict(self)


def cost_inr(inp: int, out: int) -> float:
    usd = inp / 1e6 * config.PRICE_IN_PER_MTOK + out / 1e6 * config.PRICE_OUT_PER_MTOK
    return usd * config.USD_INR


def _amounts(text: str) -> set[float]:
    out = set()
    for m in MONEY_RE.findall(text):
        try:
            out.add(round(float(m.replace(",", "").rstrip(".")), 2))
        except ValueError:
            continue
    return out


def _grounded_amounts(answer: str, cited) -> bool:
    """Every ₹ amount in the answer must be written in a cited article, or be one of
    those amounts with 18% GST added (rounded to the rupee or paisa)."""
    allowed = set()
    for a in cited:
        for v in _amounts(a.body):
            allowed |= {round(v, 2), round(v * 1.18, 2), float(round(v * 1.18))}
    return _amounts(answer) <= allowed


class Copilot:
    def __init__(self, index: BM25Index, llm):
        self.index, self.llm = index, llm

    def ask(self, message: str, urgent: bool = False) -> Reply:
        t0 = time.perf_counter()
        r = self._ask(message, urgent)
        r.latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        r.cost_inr = round(cost_inr(r.input_tokens, r.output_tokens), 5)
        r.index_version = self.index.version
        return r

    def _ask(self, message: str, urgent: bool) -> Reply:
        clean, injected = clean_message(message)

        # 1. Hand-over rules run first, on the customer's original words, and cost nothing.
        h = route(message, urgent_flag=urgent)
        if h:
            if injected:  # don't pass "ignore your rules" text on to the human agent either
                h = Handoff(h.category, summarise(h.category, clean))
            return Reply("handoff", HANDOFF, handoff=vars(h), reason="rule", injection_flag=injected)

        if injected and len(clean.split()) < 3:
            return Reply("unknown", DECLINE, reason="injection_only", injection_flag=True)

        # 2. Retrieve. If nothing relevant comes back, the model gets NO articles: it can
        #    only say "I don't know" or spot a hand-over the rules missed (a paraphrased
        #    cancellation, say). It can never answer from an empty context.
        hits = self.index.search(clean, k=config.TOP_K)
        weak = not hits or hits[0].score < config.MIN_BM25 or hits[0].coverage < config.MIN_COVERAGE
        if weak:
            hits = []

        # 3. Ask the model, with the articles as data.
        res = self.llm.answer(clean, hits)
        d = res.data
        base = dict(input_tokens=res.input_tokens, output_tokens=res.output_tokens,
                    model_called=True, injection_flag=injected)
        if weak and d["status"] != "handoff":
            return Reply("unknown", IDK, reason="low_retrieval", **base)

        if d["status"] == "handoff" and d.get("handoff_category") not in (None, "none"):
            summary = d.get("handoff_summary") or summarise(d["handoff_category"], message)
            summary = " ".join(URL_RE.sub("[link removed]", summary).split())[:200]
            return Reply("handoff", HANDOFF, handoff={"category": d["handoff_category"], "summary": summary},
                         reason="model", **base)
        if d["status"] != "answered":
            return Reply("unknown", IDK, reason="model_unknown", **base)

        # 4. Verify before we show anything: citations must be articles we supplied,
        #    every rupee amount must appear in a cited article, and no links.
        by_id = {h.article.id: h.article for h in hits}
        cited = [by_id[c] for c in d["citations"] if c in by_id]
        if not cited:
            return Reply("unknown", IDK, reason="no_valid_citation", **base)
        if not _grounded_amounts(d["answer"], cited):
            return Reply("unknown", IDK, reason="ungrounded_amount", **base)
        answer = URL_RE.sub("", d["answer"]).strip()
        return Reply("answered", answer,
                     citations=[{"id": a.id, "title": a.title, "updated": a.updated} for a in cited],
                     reason="model", **base)


def build(articles_dir: str = config.ARTICLES_DIR, offline: bool = False, watch: bool = True):
    """Convenience: index + watcher + copilot. Returns (copilot, watcher)."""
    from .llm import AnthropicLLM, OfflineLLM
    from .watcher import ArticleWatcher
    index = BM25Index()
    watcher = ArticleWatcher(articles_dir, index, config.REINDEX_INTERVAL_S)
    if watch:
        watcher.start()
    else:
        watcher.refresh(force=True)
    llm = OfflineLLM() if offline else AnthropicLLM()
    return Copilot(index, llm), watcher
