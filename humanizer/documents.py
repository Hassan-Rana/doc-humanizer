"""Reading and writing documents.

Word (.docx): paragraphs and table cells are edited in place, so headings, styles, lists,
tables, images and page layout stay as they were. A rewritten paragraph keeps the
formatting of its first run; mixed formatting inside one paragraph (for example a single
bold word) is kept only when the paragraph is left unchanged.

PDF: a PDF has no paragraphs, only positioned lines of text, so its layout cannot be
edited. The text is extracted, lines are joined back into paragraphs, and the result is
written as a new Word document.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from docx import Document

SKIP_STYLES = ("heading", "title", "subtitle", "caption", "toc", "bibliography", "quote")
REF_HEADINGS = re.compile(r"^\s*(\d+[.)]?\s*)?(references|bibliography|works cited|literature cited)\s*$", re.I)


@dataclass
class Block:
    """One editable piece of text and where it lives."""
    text: str
    kind: str            # "paragraph" or "cell"
    style: str = ""
    editable: bool = True
    ref: object = None   # python-docx Paragraph for docx inputs


def is_editable(text: str, style: str = "") -> bool:
    t = text.strip()
    if len(t.split()) < 8:                  # short lines: titles, labels, list fragments
        return False
    if any(s in style.lower() for s in SKIP_STYLES):
        return False
    letters = sum(c.isalpha() for c in t)
    if letters < 0.6 * len(t):              # tables of numbers, equations, code
        return False
    return True


# ---------------- Word ----------------

def read_docx(path: str | Path):
    doc = Document(str(path))
    blocks: list[Block] = []
    in_refs = False
    for p in _iter_paragraphs(doc):
        style = p.style.name if p.style is not None else ""
        if REF_HEADINGS.match(p.text) or (style.lower().startswith("heading") and REF_HEADINGS.match(p.text)):
            in_refs = True
        elif style.lower().startswith("heading"):
            in_refs = False
        kind = "cell" if p._parent.__class__.__name__ == "_Cell" else "paragraph"
        blocks.append(Block(p.text, kind, style, editable=(not in_refs) and is_editable(p.text, style), ref=p))
    return doc, blocks


def _iter_paragraphs(doc):
    yield from doc.paragraphs
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                yield from cell.paragraphs


def set_paragraph_text(paragraph, text: str) -> None:
    runs = paragraph.runs
    if not runs:
        paragraph.add_run(text)
        return
    runs[0].text = text
    for r in runs[1:]:
        r.text = ""


def write_docx(doc, blocks: list[Block], new_texts: dict[int, str], path: str | Path) -> None:
    for i, t in new_texts.items():
        if t != blocks[i].text:
            set_paragraph_text(blocks[i].ref, t)
    doc.save(str(path))


# ---------------- PDF ----------------

def read_pdf(path: str | Path) -> list[Block]:
    import pdfplumber
    lines: list[tuple[str, float, float]] = []   # text, font size, gap above
    with pdfplumber.open(str(path)) as pdf:
        for page in pdf.pages:
            words = page.extract_words(extra_attrs=["size"], keep_blank_chars=False, use_text_flow=True)
            rows: dict[int, list] = {}
            for w in words:
                rows.setdefault(round(w["top"]), []).append(w)
            prev_bottom = None
            for top in sorted(rows):
                ws = sorted(rows[top], key=lambda w: w["x0"])
                text = " ".join(w["text"] for w in ws)
                size = max(w["size"] for w in ws)
                gap = 0 if prev_bottom is None else top - prev_bottom
                prev_bottom = max(w["bottom"] for w in ws)
                lines.append((text, size, gap))
            lines.append(("", 0, 99))       # page break ends a paragraph
    return _lines_to_blocks(lines)


def _lines_to_blocks(lines) -> list[Block]:
    sizes = sorted(s for t, s, _ in lines if t)
    body = sizes[len(sizes) // 2] if sizes else 10
    blocks, cur, cur_size = [], [], body
    gaps = sorted(g for t, _, g in lines if t and 0 < g < 50)
    normal_gap = gaps[len(gaps) // 2] if gaps else 3

    def flush():
        if cur:
            text = " ".join(cur)
            text = re.sub(r"(\w)-\s+(\w)", r"\1\2", text)     # re-join hyphenated line breaks
            style = "Heading" if cur_size > body * 1.15 else ""
            blocks.append(Block(text, "paragraph", style, editable=is_editable(text, style)))
            cur.clear()

    for text, size, gap in lines:
        if not text:
            flush()
            continue
        new_para = gap > normal_gap * 1.8 or abs(size - cur_size) > 0.5
        if cur and cur[-1].rstrip().endswith((".", "!", "?", ":")) and gap > normal_gap * 1.3:
            new_para = True
        if new_para:
            flush()
            cur_size = size
        if not cur:
            cur_size = size
        cur.append(text)
    flush()
    in_refs = False
    for b in blocks:
        if REF_HEADINGS.match(b.text):
            in_refs = True
        if in_refs:
            b.editable = False
    return blocks


def write_blocks_docx(blocks: list[Block], new_texts: dict[int, str], path: str | Path) -> None:
    doc = Document()
    for i, b in enumerate(blocks):
        t = new_texts.get(i, b.text)
        if b.style == "Heading":
            doc.add_heading(t, level=2)
        else:
            doc.add_paragraph(t)
    doc.save(str(path))


def read_text(path: str | Path) -> list[Block]:
    raw = Path(path).read_text(encoding="utf-8")
    paras = [p.strip() for p in re.split(r"\n\s*\n", raw) if p.strip()]
    return [Block(re.sub(r"\s*\n\s*", " ", p), "paragraph",
                  "Heading" if p.startswith("#") else "",
                  editable=not p.startswith("#") and is_editable(p)) for p in paras]
