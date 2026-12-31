"""Readability statistics shown in the report, before and after editing."""
from __future__ import annotations

import re
import statistics

from .rules import count_tells

SENT = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"“(])")
PASSIVE = re.compile(r"\b(is|are|was|were|be|been|being)\s+(\w+ly\s+)?\w+(ed|en)\b", re.I)


def sentences(text: str) -> list[str]:
    return [s for s in SENT.split(text.strip()) if s.strip()]


def describe(paragraphs: list[str]) -> dict:
    text = " ".join(paragraphs)
    sents = [s for p in paragraphs for s in sentences(p)]
    lengths = [len(s.split()) for s in sents] or [0]
    words = len(text.split())
    return {
        "words": words,
        "sentences": len(sents),
        "avg_sentence_words": round(statistics.mean(lengths), 1),
        "sentence_length_spread": round(statistics.pstdev(lengths), 1),
        "long_sentences_over_30_words": sum(1 for n in lengths if n > 30),
        "passive_constructions": len(PASSIVE.findall(text)),
        "stock_phrases": count_tells(text),
    }
