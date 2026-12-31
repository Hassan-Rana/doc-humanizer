"""The humanizer agent: reads a document, decides what to edit, rewrites, checks and reports.

For every paragraph the agent
  1. skips text that should not be touched (headings, captions, references, tables of
     numbers, short lines);
  2. runs the rule-based clean-up;
  3. if a language model is configured, asks it to rewrite the paragraph in the chosen tone;
  4. verifies the rewrite (numbers, citations, links, length, no commentary); on failure it
     retries once at a lower temperature, then falls back to the rule-only version;
  5. records the result for the change report.
"""
from __future__ import annotations

import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import documents, guard, report, rules, stats
from .llm import Backend


@dataclass
class ParagraphResult:
    index: int
    original: str
    final: str
    method: str                       # "unchanged", "rules", "model", "rules (model rejected)"
    notes: list[str] = field(default_factory=list)


@dataclass
class RunResult:
    output_path: Path
    report_path: Path
    results: list[ParagraphResult]
    before: dict
    after: dict
    seconds: float


class HumanizerAgent:
    def __init__(self, backend: Backend | None = None, tone: str = "academic", use_rules: bool = True,
                 progress: Callable[[int, int], None] | None = None):
        self.backend, self.tone, self.use_rules, self.progress = backend, tone, use_rules, progress

    # ---- one paragraph ----
    def edit(self, text: str) -> tuple[str, str, list[str]]:
        notes: list[str] = []
        current = text
        if self.use_rules:
            current, changes = rules.apply_rules(text)
            if changes:
                notes.append(f"{len(changes)} stock phrase(s) cleaned")
        if self.backend is None:
            return current, ("rules" if current != text else "unchanged"), notes
        for attempt, temp in enumerate((0.7, 0.3)):
            try:
                candidate = self.backend.rewrite(current, self.tone, temperature=temp)
            except Exception as exc:  # network error, model not pulled …
                notes.append(f"model error: {exc}")
                break
            if self.use_rules:
                candidate, _ = rules.apply_rules(candidate)
            verdict = guard.check(text, candidate)
            if verdict.ok:
                return candidate, "model", notes
            notes.append(f"attempt {attempt + 1} rejected: {'; '.join(verdict.problems)}")
        return current, ("rules (model rejected)" if current != text else "unchanged"), notes

    # ---- whole document ----
    def run(self, input_path: str | Path, output_path: str | Path | None = None,
            report_path: str | Path | None = None) -> RunResult:
        t0 = time.time()
        src = Path(input_path)
        ext = src.suffix.lower()
        out = Path(output_path) if output_path else src.with_name(f"{src.stem}_humanized.docx")
        rep = Path(report_path) if report_path else out.with_suffix(".report.html")

        if ext == ".docx":
            doc, blocks = documents.read_docx(src)
        elif ext == ".pdf":
            doc, blocks = None, documents.read_pdf(src)
        elif ext in (".txt", ".md"):
            doc, blocks = None, documents.read_text(src)
        else:
            raise ValueError(f"unsupported file type {ext}; use .docx, .pdf, .txt or .md")

        todo = [i for i, b in enumerate(blocks) if b.editable]
        new_texts: dict[int, str] = {}
        results: list[ParagraphResult] = []
        for k, i in enumerate(todo):
            final, method, notes = self.edit(blocks[i].text)
            new_texts[i] = final
            results.append(ParagraphResult(i, blocks[i].text, final, method, notes))
            if self.progress:
                self.progress(k + 1, len(todo))

        if doc is not None:
            documents.write_docx(doc, blocks, new_texts, out)
        else:
            documents.write_blocks_docx(blocks, new_texts, out)

        before = stats.describe([r.original for r in results])
        after = stats.describe([r.final for r in results])
        res = RunResult(out, rep, results, before, after, round(time.time() - t0, 1))
        report.write_html(res, src.name, self.backend.name if self.backend else "rules only", self.tone)
        return res
