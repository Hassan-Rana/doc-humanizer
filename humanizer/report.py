"""HTML change report: what changed in every paragraph, why, and readability before/after."""
from __future__ import annotations

import difflib
import html

LABELS = {
    "words": "Words (edited paragraphs)",
    "sentences": "Sentences",
    "avg_sentence_words": "Average sentence length (words)",
    "sentence_length_spread": "Spread of sentence lengths",
    "long_sentences_over_30_words": "Sentences over 30 words",
    "passive_constructions": "Passive constructions",
    "stock_phrases": "Stock / buzzword phrases",
}


def word_diff(a: str, b: str) -> str:
    aw, bw = a.split(), b.split()
    out = []
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, aw, bw).get_opcodes():
        if op == "equal":
            out.append(html.escape(" ".join(aw[i1:i2])))
        if op in ("delete", "replace"):
            out.append(f"<del>{html.escape(' '.join(aw[i1:i2]))}</del>")
        if op in ("insert", "replace"):
            out.append(f"<ins>{html.escape(' '.join(bw[j1:j2]))}</ins>")
    return " ".join(out)


def write_html(res, source_name: str, backend: str, tone: str) -> None:
    counts: dict[str, int] = {}
    for r in res.results:
        counts[r.method] = counts.get(r.method, 0) + 1
    rows = "".join(
        f"<tr><td>{LABELS[k]}</td><td>{res.before[k]}</td><td>{res.after[k]}</td></tr>" for k in LABELS)
    paras = []
    for r in res.results:
        if r.final == r.original:
            continue
        notes = "".join(f"<li>{html.escape(n)}</li>" for n in r.notes)
        paras.append(f"""<section><div class="m">Paragraph {r.index + 1} · {html.escape(r.method)}</div>
<p class="d">{word_diff(r.original, r.final)}</p>{f'<ul>{notes}</ul>' if notes else ''}</section>""")
    summary = ", ".join(f"{v} {k}" for k, v in sorted(counts.items()))
    doc = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Change report · {html.escape(source_name)}</title>
<style>body{{font:15px/1.6 system-ui,sans-serif;max-width:900px;margin:32px auto;padding:0 20px;color:#1d2125}}
h1{{font-size:22px}}table{{border-collapse:collapse;margin:12px 0}}td,th{{border-bottom:1px solid #ddd;padding:5px 12px;text-align:left}}
section{{border:1px solid #e3e3e3;border-radius:6px;padding:10px 14px;margin:12px 0}}.m{{font-size:12px;color:#666}}
del{{background:#fde2e1;color:#8a1c1c}}ins{{background:#dff3df;color:#155d1f;text-decoration:none}}ul{{font-size:13px;color:#666;margin:4px 0}}
.note{{background:#fff7e0;border-left:3px solid #d9a400;padding:8px 12px}}</style></head><body>
<h1>Change report: {html.escape(source_name)}</h1>
<p>Backend: <b>{html.escape(backend)}</b> · tone: <b>{html.escape(tone)}</b> · {len(res.results)} paragraphs checked
({html.escape(summary)}) · {res.seconds} s · output: <code>{html.escape(res.output_path.name)}</code></p>
<p class="note">Read every change before you use the document. The checks catch dropped numbers, citations and links,
but not every change of meaning.</p>
<h2>Readability</h2><table><tr><th></th><th>Before</th><th>After</th></tr>{rows}</table>
<h2>Changes</h2>{''.join(paras) or '<p>No paragraphs were changed.</p>'}
</body></html>"""
    res.report_path.write_text(doc, encoding="utf-8")
