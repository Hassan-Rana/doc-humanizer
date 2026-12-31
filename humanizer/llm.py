"""Language-model backends.

* ``ollama``  – a model running locally through Ollama (free, offline; default llama3.1:8b).
* ``openai``  – any OpenAI-compatible chat API (OpenAI, Groq, OpenRouter, LM Studio …).
                Set OPENAI_API_KEY, and OPENAI_BASE_URL for providers other than OpenAI.
* ``none``    – no model; only the rule-based clean-up runs.
"""
from __future__ import annotations

import os

import requests

TONES = {
    "academic": "formal academic prose for a university report or thesis, but plain and direct",
    "professional": "clear professional writing for work documents",
    "casual": "relaxed, conversational writing",
}

SYSTEM = (
    "You are a careful human editor. You rewrite one paragraph at a time so it reads as if a "
    "thoughtful person wrote it: plain words, varied sentence length and structure, active voice "
    "where natural, no filler, no clichés and no buzzwords (avoid words such as delve, leverage, "
    "utilize, robust, seamless, pivotal, tapestry, furthermore, moreover).\n"
    "Rules you must follow:\n"
    "1. Keep the meaning exactly. Do not add facts, examples, opinions or claims.\n"
    "2. Keep every number, unit, date, name, technical term, citation such as [3] or "
    "(Smith, 2020), formula and link exactly as written.\n"
    "3. Keep roughly the same length.\n"
    "4. Output only the rewritten paragraph: no title, no quotes, no comments."
)


def prompt(paragraph: str, tone: str) -> str:
    return f"Style: {TONES.get(tone, TONES['academic'])}.\n\nParagraph:\n{paragraph}"


class Backend:
    name = "none"

    def rewrite(self, paragraph: str, tone: str, temperature: float = 0.7) -> str:  # pragma: no cover
        raise NotImplementedError


class Ollama(Backend):
    name = "ollama"

    def __init__(self, model: str = "llama3.1:8b", host: str | None = None, timeout: int = 180):
        self.model, self.timeout = model, timeout
        self.host = (host or os.environ.get("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")

    def rewrite(self, paragraph, tone, temperature=0.7):
        r = requests.post(f"{self.host}/api/chat", timeout=self.timeout, json={
            "model": self.model, "stream": False, "options": {"temperature": temperature},
            "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": prompt(paragraph, tone)}]})
        r.raise_for_status()
        return clean_output(r.json()["message"]["content"])


class OpenAICompatible(Backend):
    name = "openai"

    def __init__(self, model: str = "gpt-4o-mini", base_url: str | None = None, api_key: str | None = None,
                 timeout: int = 120):
        self.model, self.timeout = model, timeout
        self.base_url = (base_url or os.environ.get("OPENAI_BASE_URL") or "https://api.openai.com/v1").rstrip("/")
        self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
        if not self.api_key:
            raise RuntimeError("Set OPENAI_API_KEY (or pass api_key) to use the openai backend.")

    def rewrite(self, paragraph, tone, temperature=0.7):
        r = requests.post(f"{self.base_url}/chat/completions", timeout=self.timeout,
                          headers={"Authorization": f"Bearer {self.api_key}"},
                          json={"model": self.model, "temperature": temperature,
                                "messages": [{"role": "system", "content": SYSTEM},
                                             {"role": "user", "content": prompt(paragraph, tone)}]})
        r.raise_for_status()
        return clean_output(r.json()["choices"][0]["message"]["content"])


def clean_output(text: str) -> str:
    """Strip quotes and 'Here is …:' lines that small models sometimes add."""
    t = text.strip()
    lines = t.splitlines()
    if lines and lines[0].rstrip().endswith(":") and len(lines[0]) < 80:
        t = "\n".join(lines[1:]).strip()
    if len(t) > 1 and t[0] in "\"“'" and t[-1] in "\"”'":
        t = t[1:-1].strip()
    return t


def make_backend(name: str, model: str | None = None, **kw) -> Backend | None:
    name = (name or "none").lower()
    if name == "none":
        return None
    if name == "ollama":
        return Ollama(model or "llama3.1:8b", **kw)
    if name == "openai":
        return OpenAICompatible(model or "gpt-4o-mini", **kw)
    raise ValueError(f"unknown backend {name!r}; use ollama, openai or none")
