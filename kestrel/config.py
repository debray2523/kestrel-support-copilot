"""All tunable settings in one place. Override with environment variables."""
import os

MODEL = os.getenv("KESTREL_MODEL", "claude-haiku-5-5")
# Claude Haiku 5.5 list price, USD per million tokens (prompts under 100K tokens).
PRICE_IN_PER_MTOK = float(os.getenv("KESTREL_PRICE_IN", "0.10"))
PRICE_OUT_PER_MTOK = float(os.getenv("KESTREL_PRICE_OUT", "0.50"))
# Conservative exchange-rate assumption; change it to today's rate.
USD_INR = float(os.getenv("KESTREL_USD_INR", "90"))

ARTICLES_DIR = os.getenv("KESTREL_ARTICLES", os.path.join(os.path.dirname(__file__), "..", "articles"))
# How often the watcher checks articles for edits. The brief allows 15 minutes.
REINDEX_INTERVAL_S = float(os.getenv("KESTREL_REINDEX_S", "30"))

TOP_K = 3                 # articles passed to the model
MIN_BM25 = 2.0            # below this top score we say "I don't know" without calling the model
MIN_COVERAGE = 0.34       # share of content words of the question found in the top article
MAX_OUTPUT_TOKENS = 400
