"""Checks that a rewritten paragraph still says the same thing.

A language model can quietly drop a number, change a citation or invent a claim. Every
rewrite is compared with the original; if a check fails, the agent retries once and then
falls back to the safe, rule-only version of the paragraph.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

NUM = re.compile(r"(?<![\w.])[-−]?\d+(?:[.,]\d+)*(?:\s?%)?")
CITE = re.compile(r"\[\d+(?:[,–-]\s?\d+)*\]|\([A-Z][A-Za-z\-]+(?: et al\.)?(?:,? (?:and|&) [A-Z][A-Za-z\-]+)?,? \d{4}[a-z]?\)")
DIGIT_TOKEN = re.compile(r"[\w.\-/µ³²°%]*\d[\w.\-/µ³²°%]*")   # PM2.5, CO2, v1.2, 2019–2023
URL = re.compile(r"https?://\S+|www\.\S+|\S+@\S+\.\w+")


def _norm_num(s: str) -> str:
    return s.replace("−", "-").replace(" ", "").replace(",", "")


@dataclass
class Verdict:
    ok: bool
    problems: list[str] = field(default_factory=list)


def check(original: str, rewritten: str, min_ratio: float = 0.6, max_ratio: float = 1.5) -> Verdict:
    problems = []
    if not rewritten.strip():
        return Verdict(False, ["empty output"])
    o_nums = sorted(_norm_num(x) for x in NUM.findall(original))
    r_nums = sorted(_norm_num(x) for x in NUM.findall(rewritten))
    missing = [n for n in o_nums if n not in r_nums]
    added = [n for n in r_nums if n not in o_nums]
    if missing:
        problems.append(f"numbers missing: {', '.join(missing[:5])}")
    if added:
        problems.append(f"new numbers added: {', '.join(added[:5])}")
    o_tok = {t.strip(".-/") for t in DIGIT_TOKEN.findall(original)}
    r_tok = {t.strip(".-/") for t in DIGIT_TOKEN.findall(rewritten)}
    lost = sorted(t for t in o_tok - r_tok if _norm_num(t) not in r_nums)
    if lost and not missing:
        problems.append(f"terms with digits changed: {', '.join(lost[:5])}")
    for name, rx in (("citations", CITE), ("links", URL)):
        o, r = set(rx.findall(original)), set(rx.findall(rewritten))
        if o - r:
            problems.append(f"{name} changed or missing: {', '.join(sorted(o - r)[:3])}")
    ratio = len(rewritten.split()) / max(len(original.split()), 1)
    if not (min_ratio <= ratio <= max_ratio):
        problems.append(f"length changed too much ({ratio:.0%} of original)")
    low = rewritten.lower()
    for bad in ("here is", "here's the rewritten", "rewritten paragraph", "as an ai", "i cannot", "certainly!"):
        if low.startswith(bad) or f"\n{bad}" in low:
            problems.append("model added its own commentary")
            break
    return Verdict(not problems, problems)
