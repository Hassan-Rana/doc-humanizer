"""Rule-based clean-up: the stock phrases and habits that make text sound machine-written.

Works without any language model. Each rule is a regular expression and a replacement;
every change is recorded so the report can show what was edited and why.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

# (pattern, replacement, reason). Patterns are case-insensitive; replacements keep the
# capitalisation of the first letter of the match.
PHRASES: list[tuple[str, str, str]] = [
    # empty openers
    (r"\bin today's (fast-paced|rapidly evolving|ever-changing|digital|modern) (world|landscape|era|age)\s*,\s*", "", "empty opener"),
    (r"\bin the (ever-evolving|rapidly evolving|dynamic) (landscape|world|field|realm) of\b", "in", "empty opener"),
    (r"\bin the realm of\b", "in", "inflated phrase"),
    (r"\bwhen it comes to\b", "for", "wordy"),
    (r"\bit is (important|crucial|essential|worth) (to note|noting) that\s*", "", "filler"),
    (r"\bit should be noted that\s*", "", "filler"),
    (r"\bit is worth mentioning that\s*", "", "filler"),
    (r"\bneedless to say,?\s*", "", "filler"),
    (r"\bat the end of the day,?\s*", "", "cliché"),
    (r"\ball in all,?\s*", "overall, ", "cliché"),
    (r"\bin conclusion,?\s*", "", "signposting"),
    (r"\bin summary,?\s*", "", "signposting"),
    (r"\bto sum up,?\s*", "", "signposting"),
    # overused AI vocabulary
    (r"\bdelve(s|d)? into\b", r"examine\1", "overused word"),
    (r"\bdelving into\b", "examining", "overused word"),
    (r"\bembark(s|ed)? on\b", r"start\1", "overused word"),
    (r"\bembarking on\b", "starting", "overused word"),
    (r"\bunderscore(s|d)?\b", r"highlight\1", "overused word"),
    (r"\bshowcase(s|d)?\b", r"show\1", "overused word"),
    (r"\bshowcasing\b", "showing", "overused word"),
    (r"\bleverag(e|es|ed|ing)\b", lambda m: {"e": "use", "es": "uses", "ed": "used", "ing": "using"}[m.group(1).lower()], "overused word"),
    (r"\butiliz(e|es|ed|ing)\b", lambda m: {"e": "use", "es": "uses", "ed": "used", "ing": "using"}[m.group(1).lower()], "wordy"),
    (r"\butilis(e|es|ed|ing)\b", lambda m: {"e": "use", "es": "uses", "ed": "used", "ing": "using"}[m.group(1).lower()], "wordy"),
    (r"\bfacilitat(e|es|ed|ing)\b", lambda m: {"e": "support", "es": "supports", "ed": "supported", "ing": "supporting"}[m.group(1).lower()], "wordy"),
    (r"\ba (wide|diverse|broad) (range|array|spectrum) of\b", "many", "inflated phrase"),
    (r"\ba plethora of\b", "many", "inflated phrase"),
    (r"\bmyriad of\b", "many", "inflated phrase"),
    (r"\bplays? a (crucial|pivotal|vital|key|significant) role in\b", "is important for", "inflated phrase"),
    (r"\bof (pivotal|paramount|utmost) importance\b", "very important", "inflated phrase"),
    (r"\bthe (pivotal|paramount) importance of\b", "the importance of", "inflated phrase"),
    (r"\bseamless(ly)?\b", lambda m: "smooth" + ("ly" if m.group(1) else ""), "overused word"),
    (r"\bcutting-edge\b", "advanced", "overused word"),
    (r"\bgame-?changer\b", "major change", "overused word"),
    (r"\btapestry\b", "mix", "overused word"),
    (r"\btestament to\b", "sign of", "overused word"),
    (r"\bin order to\b", "to", "wordy"),
    (r"\bdue to the fact that\b", "because", "wordy"),
    (r"\bin light of the fact that\b", "because", "wordy"),
    (r"\bfor the purpose of\b", "for", "wordy"),
    (r"\bwith regard(s)? to\b", "about", "wordy"),
    (r"\bprior to\b", "before", "wordy"),
    (r"\bsubsequent to\b", "after", "wordy"),
    # heavy transitions at the start of a sentence
    (r"(?<=[.!?]\s)(Furthermore|Moreover|Additionally),\s*", "", "stacked transition"),
    (r"^(Furthermore|Moreover|Additionally),\s*", "", "stacked transition"),
]

_COMPILED = [(re.compile(p, re.IGNORECASE | re.MULTILINE), r, why) for p, r, why in PHRASES]

# phrases counted in the report as typical of AI-generated text
TELLS = [
    "delve", "in today's", "it is important to note", "it is worth noting", "furthermore", "moreover",
    "additionally", "plays a crucial role", "plays a pivotal role", "a wide range of", "a plethora of",
    "seamless", "robust", "leverage", "utilize", "underscore", "showcase", "tapestry", "testament to",
    "in the realm of", "embark", "cutting-edge", "game-changer", "in conclusion", "needless to say",
    "ever-evolving", "navigate the complexities", "unlock the potential", "pivotal", "paramount",
]


@dataclass
class Change:
    before: str
    after: str
    reason: str


def _match_case(src: str, repl: str) -> str:
    if not repl or not src:
        return repl
    if src[0].isupper():
        return repl[0].upper() + repl[1:]
    return repl


def apply_rules(text: str) -> tuple[str, list[Change]]:
    """Return the cleaned text and the list of changes made."""
    changes: list[Change] = []
    out = text
    for rx, repl, why in _COMPILED:
        def sub(m, repl=repl, why=why):
            new = repl(m) if callable(repl) else m.expand(repl)
            new = _match_case(m.group(0), new)
            changes.append(Change(m.group(0), new, why))
            return new
        out = rx.sub(sub, out)
    # em dashes used as general punctuation -> commas (keep number ranges like 2019–2023)
    def dash(m):
        changes.append(Change(m.group(0), ", ", "em dash"))
        return ", "
    out = re.sub(r"\s*—\s*", dash, out)
    # tidy: capital letter at sentence start after a deleted opener, doubled spaces, ", ," etc.
    out = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m.group(1) + m.group(2).upper(), out)
    out = re.sub(r"\s{2,}", " ", out)
    out = re.sub(r"\s+([,.;:!?])", r"\1", out)
    out = re.sub(r",\s*,", ",", out)
    out = re.sub(r",\s*\.", ".", out)
    return out.strip(), changes


def count_tells(text: str) -> int:
    low = text.lower()
    return sum(low.count(t) for t in TELLS)
