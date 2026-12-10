"""BM25 retrieval over help articles, in pure Python (no vector database).

300 articles is small: the whole index rebuilds in milliseconds, which is what
makes the freshness requirement cheap. Titles are counted twice so a question
that names an article's topic ranks it first.
"""
import math
import re
import threading
from collections import Counter
from dataclasses import dataclass

from .articles import Article

STOP = set("""a an the and or but if of to in on at for from by with about as is are was were be been being
i me my we our you your it its this that these those do does did can could would should will shall may might
how what when where which who whom why there here not no yes so than then too very just also any all some
get got have has had please hi hello thanks thank kestrel want need know tell help""".split())

# A few support synonyms so customer words meet article words.
SYNONYMS = {
    "wifi": ["wi-fi", "wireless"], "wi-fi": ["wifi"], "pay": ["payment"], "paid": ["payment"],
    "price": ["prices", "cost", "plan"], "cost": ["price", "charge"], "fee": ["charge", "fees"],
    "slow": ["speed"], "down": ["outage", "problem"], "working": ["outage", "problem", "restart"],
    "broken": ["problem"], "dead": ["outage", "problem"], "outage": ["down"], "modem": ["router"],
    "password": ["password"], "move": ["relocation", "relocate"], "moving": ["relocation", "relocate"],
    "shift": ["relocation", "relocate"], "upgrade": ["upgrade"], "invoice": ["invoices", "bill"],
    "bill": ["billing", "invoice"], "late": ["late"], "light": ["lights"], "red": ["los"],
}


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9₹][a-z0-9₹,.-]*[a-z0-9]|[a-z0-9]", text.lower())
    out = []
    for w in words:
        w = w.strip(".,-")
        if w and w not in STOP:
            out.append(w[:-1] if len(w) > 4 and w.endswith("s") and not w.endswith("ss") else w)
    return out


def expand(qtokens: list[str]) -> list[str]:
    out = list(qtokens)
    for t in qtokens:
        out.extend(SYNONYMS.get(t, []))
    return out


@dataclass
class Hit:
    article: Article
    score: float
    coverage: float   # share of the question's content words found in this article


class BM25Index:
    def __init__(self, k1: float = 1.4, b: float = 0.75):
        self.k1, self.b = k1, b
        self._lock = threading.RLock()
        self.articles: dict[str, Article] = {}
        self.version = 0

    def build(self, articles: dict[str, Article]) -> None:
        docs = {}
        for aid, a in articles.items():
            docs[aid] = Counter(tokens(a.title) * 2 + tokens(a.body))
        df = Counter()
        for c in docs.values():
            df.update(c.keys())
        n = max(len(docs), 1)
        avgdl = sum(sum(c.values()) for c in docs.values()) / n
        idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        with self._lock:   # swap in one step so readers never see half an index
            self.articles, self._docs, self._idf, self._avgdl = articles, docs, idf, avgdl
            self.version += 1

    def search(self, query: str, k: int = 3) -> list[Hit]:
        with self._lock:
            articles, docs, idf, avgdl = self.articles, self._docs, self._idf, self._avgdl
        q = tokens(query)
        qx = expand(q)
        scored = []
        for aid, tf in docs.items():
            dl = sum(tf.values())
            s = 0.0
            for t in qx:
                f = tf.get(t)
                if f:
                    s += idf[t] * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * dl / avgdl))
            if s > 0:
                cov = sum(1 for t in set(q) if t in tf or any(x in tf for x in SYNONYMS.get(t, []))) / max(len(set(q)), 1)
                scored.append(Hit(articles[aid], s, cov))
        scored.sort(key=lambda h: h.score, reverse=True)
        return scored[:k]
