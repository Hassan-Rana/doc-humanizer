# Doc Humanizer

![tests](https://github.com/Hassan-Rana/doc-humanizer/actions/workflows/tests.yml/badge.svg)

An agent that rewrites stiff, AI-sounding text in **Word (.docx)** and **PDF** documents into plain, natural writing. It keeps the meaning, every number, citation and link, and shows you every change it made.

It runs **offline on your own computer** with a local model (Llama 3.1 through Ollama). It can also use any OpenAI-compatible API, or a rules-only mode that needs no model at all.

## What the agent does

For every paragraph in your document, the agent goes through five steps:

1. **Decides whether to touch it.** It skips headings, titles, captions, the reference list, tables, equations and short lines.
2. **Cleans up stock phrases with rules.** These are the habits that make text sound machine-written:
   - empty openers: *"In today's fast-paced world, …"*
   - filler: *"It is important to note that …"*
   - buzzwords: *delve, leverage, utilize, underscore, showcase, seamless, tapestry …*
   - stacked transitions: *Furthermore, Moreover, Additionally*
   - wordy phrases: *in order to, due to the fact that*
   - em dashes used as general punctuation
3. **Rewrites the paragraph with a language model** in the tone you choose: academic, professional or casual. The model is told to use plain words and varied sentences, and to change no facts.
4. **Checks the rewrite against the original.** It flags:
   - a number that is missing or new, including numbers inside terms such as *PM2.5* or *CO2*
   - a citation that changed, such as *[3]* or *(Smith, 2020)*
   - a link that is missing
   - a length that changed too much
   - commentary the model added, such as *"Here is the rewritten paragraph:"*

   If a check fails, the agent retries once. If it fails again, it keeps the safe, rules-only version of that paragraph.
5. **Writes the result and a change report.** You get the edited document and an HTML report that shows every paragraph with deletions and insertions highlighted, why each change was made, and readability figures before and after: sentence length, passive voice and stock phrases.

### Formatting

- **Word files** are edited in place. Headings, styles, lists, tables, images and page layout stay exactly as they were.
- **PDF files** have no editable paragraphs, only positioned lines of text. The agent extracts the text, rebuilds the paragraphs (re-joining words split across lines) and writes a new Word document.

## Example

Here is part of [`examples/make_sample.py`](examples/make_sample.py), a short report written in a typical AI-assistant style, before and after **rules-only** mode (no model):

> **Before:** In today's fast-paced world, urban air pollution plays a crucial role in shaping public health outcomes. It is important to note that cities across Europe are embarking on ambitious programmes to expand green spaces. Furthermore, these initiatives leverage a wide range of nature-based solutions in order to underscore the pivotal importance of sustainable urban design.
>
> **After:** Urban air pollution is important for shaping public health outcomes. Cities across Europe are starting ambitious programmes to expand green spaces. These initiatives use many nature-based solutions to highlight the importance of sustainable urban design.

Across the whole sample, stock phrases fell from **21 to 1** and the average sentence length from **20 to 16.5 words**. All numbers, citations, headings, the table and the reference list are unchanged. The full report is in [`examples/sample_rules_only.report.html`](examples/sample_rules_only.report.html).

With a model, the rewrite goes further: sentence structure and rhythm change too, not only individual phrases.

## How to use it on your PC (Windows, macOS or Linux)

**Windows shortcut:** after cloning or downloading, double-click **`Install and start.bat`**. It installs the packages, downloads the local model if Ollama is installed, and opens the app in your browser. The steps below do the same by hand.

**1. Install Python 3.10+ and the tool**

```bash
git clone https://github.com/Hassan-Rana/doc-humanizer.git
cd doc-humanizer
pip install -r requirements.txt
```

**2. Install a free local model** (skip this if you'll use rules-only mode or an API)

- Download Ollama from [ollama.com](https://ollama.com) and install it.
- In a terminal, run `ollama pull llama3.1:8b`. This is a one-time download of about 5 GB, and it runs on a normal laptop.

**3a. Use the web app**

```bash
streamlit run app.py
```

Your browser opens. Upload a `.docx` or `.pdf`, pick the engine and tone, click **Humanize**, then download the edited document and the report.

**3b. Or use the command line**

```bash
python -m humanizer "My Report.docx"                       # local model, academic tone
python -m humanizer thesis.pdf --tone professional         # PDF in, Word out
python -m humanizer essay.docx --backend none              # rules only, no model needed
python -m humanizer essay.docx --backend openai --model gpt-4o-mini   # needs OPENAI_API_KEY
```

The output is saved next to the input as `<name>_humanized.docx`, with `<name>_humanized.report.html` beside it.

**Other API providers.** For Groq, OpenRouter, LM Studio or another OpenAI-compatible provider, set `OPENAI_BASE_URL` and `OPENAI_API_KEY`.

## Project structure

| File | Purpose |
|---|---|
| `humanizer/agent.py` | The agent loop: select → clean → rewrite → verify → retry or fall back → report |
| `humanizer/rules.py` | Stock-phrase rules, each with the reason shown in the report |
| `humanizer/llm.py` | Ollama and OpenAI-compatible backends, and the editing prompt |
| `humanizer/guard.py` | Fact checks: numbers, digit terms, citations, links, length, commentary |
| `humanizer/documents.py` | Word in-place editing, PDF text extraction and paragraph rebuilding |
| `humanizer/report.py`, `stats.py` | HTML change report and readability statistics |
| `app.py` | Streamlit web app |
| `tests/` | 16 tests, run on every push with GitHub Actions |

The tests use a stand-in "fake model" that rewrites correctly, drops a number, adds commentary, or crashes. They check that the agent accepts good rewrites, rejects bad ones, never loses a number or citation, and never crashes.

## Use it responsibly

- **It edits, it doesn't verify.** The checks catch dropped numbers, citations and links, but not every subtle change of meaning. Read the change report before you use the document.
- **It doesn't make work yours.** It improves the wording of text you already have. If you submit the document for a course, a thesis or a job, follow that institution's rules on AI tools and disclose its use where they require it.
- **No detector promises.** It's an editor, not a tool for beating AI-detection software, and it makes no claims about detector scores.

---
Muhammad Hassan · MSc Data Science, University of Debrecen
