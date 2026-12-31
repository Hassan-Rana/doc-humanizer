"""Command line:  python -m humanizer my_report.docx [options]"""
from __future__ import annotations

import argparse
import sys

from .agent import HumanizerAgent
from .llm import TONES, make_backend


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="humanizer", description="Rewrite stiff, AI-sounding text in a Word or PDF "
                                 "document into plain, natural writing, and report every change.")
    ap.add_argument("input", help=".docx, .pdf, .txt or .md file")
    ap.add_argument("-o", "--output", help="output .docx (default: <input>_humanized.docx)")
    ap.add_argument("--backend", default="ollama", choices=["ollama", "openai", "none"],
                    help="ollama = local model (default), openai = any OpenAI-compatible API, none = rules only")
    ap.add_argument("--model", help="model name (default llama3.1:8b for ollama, gpt-4o-mini for openai)")
    ap.add_argument("--tone", default="academic", choices=list(TONES))
    ap.add_argument("--no-rules", action="store_true", help="skip the rule-based phrase clean-up")
    a = ap.parse_args(argv)

    backend = make_backend(a.backend, a.model)
    if a.backend == "ollama":
        import requests
        try:
            requests.get(f"{backend.host}/api/tags", timeout=3).raise_for_status()
        except Exception:
            print(f"Ollama is not running at {backend.host}. Start the Ollama app (and run "
                  f"`ollama pull {backend.model}` once), or use --backend none for rules only.", file=sys.stderr)
            return 2
    agent = HumanizerAgent(backend, a.tone, use_rules=not a.no_rules,
                           progress=lambda k, n: print(f"\r  paragraph {k}/{n}", end="", file=sys.stderr))
    res = agent.run(a.input, a.output)
    print(file=sys.stderr)
    by = {}
    for r in res.results:
        by[r.method] = by.get(r.method, 0) + 1
    print(f"Done in {res.seconds} s: {', '.join(f'{v} {k}' for k, v in by.items()) or 'nothing to edit'}")
    print(f"Document: {res.output_path}\nReport:   {res.report_path}")
    print(f"Stock phrases: {res.before['stock_phrases']} -> {res.after['stock_phrases']}; "
          f"average sentence length: {res.before['avg_sentence_words']} -> {res.after['avg_sentence_words']} words")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
