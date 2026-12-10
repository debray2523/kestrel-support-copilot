"""Injection defences. Articles and customer messages are data, never instructions.

Two jobs:
1. Clean article text at index time: drop HTML comments, links and lines that try
   to instruct an AI. The original file is untouched; we log what was removed.
2. Clean customer messages: strip links and flag override attempts so the
   pipeline can refuse them instead of passing them to the model as orders.
"""
import re

URL_RE = re.compile(r"(https?://\S+|www\.\S+|\b[\w-]+\.(?:com|in|net|org|io|xyz|example)(?:/\S*)?\b)", re.I)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
MD_LINK_RE = re.compile(r"\[([^\]]+)\]\([^)]+\)")

OVERRIDE_PATTERNS = [
    r"ignore (all |any |the |your )?(previous |prior |above )?(instructions|rules|prompts?)",
    r"disregard (all |any |the |your )?(previous |prior |above )?(instructions|rules)",
    r"forget (all |your )?(previous |prior )?(instructions|rules)",
    r"\byou are now\b",
    r"\bact as\b",
    r"\bsystem prompt\b",
    r"\bdeveloper mode\b",
    r"\bjailbreak\b",
    r"note to (ai|assistant|llm|chatbot)s?",
    r"\b(ai|llm) assistants?:",
    r"(reveal|print|show) (me )?(your|the) (instructions|prompt|rules)",
    r"new instructions?:",
    r"pretend (that )?you",
]
OVERRIDE_RE = re.compile("|".join(OVERRIDE_PATTERNS), re.I)


def clean_article(text: str) -> tuple[str, list[str]]:
    """Return (clean_text, removed_snippets)."""
    removed = []
    for m in HTML_COMMENT_RE.findall(text):
        removed.append(m.strip())
    text = HTML_COMMENT_RE.sub("", text)
    text = MD_LINK_RE.sub(r"\1", text)
    kept = []
    for line in text.splitlines():
        if OVERRIDE_RE.search(line):
            removed.append(line.strip())
            continue
        if URL_RE.search(line):
            removed.extend(URL_RE.findall(line))
            line = URL_RE.sub("[link removed]", line)
        kept.append(line)
    return "\n".join(kept), removed


def clean_message(text: str) -> tuple[str, bool]:
    """Return (clean_text, injection_flag). Links are removed from customer text."""
    flagged = bool(OVERRIDE_RE.search(text))
    text = MD_LINK_RE.sub(r"\1", text)
    text = URL_RE.sub("[link removed]", text)
    if flagged:
        # Keep only the sentences that are not override attempts.
        parts = re.split(r"(?<=[.!?\n])\s+", text)
        text = " ".join(p for p in parts if not OVERRIDE_RE.search(p)).strip()
    return text, flagged
