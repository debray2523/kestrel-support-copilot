"""Pre-model routing to a human. Runs before retrieval and costs nothing.

Rules are deliberately simple regular expressions so a support lead can read and
change them. The model gets a second chance to flag a hand-over (see answerer),
which catches paraphrases these rules miss.
"""
import re
from dataclasses import dataclass

RULES = {
    "urgent": [
        r"\burgent(ly)?\b", r"\basap\b", r"\bemergency\b", r"\bimmediately\b",
        r"\bright now\b.*\b(help|fix)\b", r"!!!", r"\[urgent\]",
    ],
    "cancellation": [
        r"\bcancel+(ing|ed|lation)?\b(?!.*\b(visit|appointment|technician|auto-?pay|order|add-?on|request)\b)",
        r"\b(terminate|close|discontinue|end)\b.*\b(connection|account|service|subscription|broadband)\b",
        r"\bdisconnect (my|the) (connection|service|broadband|internet)\b",
        r"\b(stop|quit|leave|leaving) (using )?kestrel\b",
        r"\bswitch(ing)? to (another|a different) (provider|isp)\b",
        r"\bstop (my |the |our )?(service|connection|broadband|internet)\b.*\b(permanently|for good|forever)\b",
        r"\b(permanently|for good)\b.*\b(stop|end|close|shut)\b",
        r"\bno longer (want|need) (the |my |our )?(service|connection|broadband|internet)\b",
    ],
    "refund": [
        r"\brefund", r"\bmoney back\b", r"\breimburse", r"\bpay (me )?back\b",
        r"\breturn (my|the) money\b", r"\bcompensat(e|ion)\b",
    ],
    "disputed_bill": [
        r"\bdispute", r"\bover-?charg", r"\bcharged (me )?twice\b", r"\bdouble[- ]charg",
        r"\bwrong(ly)? (bill|charge|amount)", r"\b(bill|charge|amount) is wrong\b",
        r"\bincorrect (bill|charge|amount)", r"\b(didn'?t|did not|never) (used?|order(ed)?|ask(ed)? for|sign(ed)? up for)\b",
        r"\bunauthori[sz]ed (charge|debit|deduction)", r"\bshould not (have been|be) charged\b",
        r"\bnot (my|our) (charge|bill)\b", r"\bfraud",
        r"\b(mistake|error)s? (on|in) (my |the |our |this )?(bill|invoice)",
        r"\b(bill|invoice|amount|charge)s? (doesn'?t|does not|don'?t|do not) match",
    ],
}
COMPILED = {k: [re.compile(p, re.I) for p in v] for k, v in RULES.items()}
# If several fire, the most sensitive category wins the label.
PRIORITY = ["urgent", "cancellation", "refund", "disputed_bill"]

LABELS = {
    "urgent": "Urgent",
    "cancellation": "Cancellation",
    "refund": "Refund",
    "disputed_bill": "Disputed bill",
}


@dataclass
class Handoff:
    category: str
    summary: str


def summarise(category: str, message: str) -> str:
    """One-line summary for the human agent: label plus the customer's words, trimmed."""
    text = " ".join(message.split())
    if len(text) > 140:
        text = text[:137].rstrip() + "..."
    return f'{LABELS.get(category, category)}: customer says "{text}"'


def route(message: str, urgent_flag: bool = False) -> Handoff | None:
    hits = [c for c in PRIORITY if any(p.search(message) for p in COMPILED[c])]
    if urgent_flag and "urgent" not in hits:
        hits.insert(0, "urgent")
    if not hits:
        return None
    return Handoff(category=hits[0], summary=summarise(hits[0], message))
