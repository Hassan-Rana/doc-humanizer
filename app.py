"""Web app:  streamlit run app.py

Upload a Word or PDF document, choose the backend and tone, and download the edited
Word document and the change report.
"""
import os
import tempfile
from pathlib import Path

import streamlit as st

from humanizer import HumanizerAgent
from humanizer.llm import TONES, make_backend

st.set_page_config(page_title="Doc Humanizer", page_icon="✍️", layout="centered")
st.title("✍️ Doc Humanizer")
st.caption("Rewrites stiff, AI-sounding text into plain, natural writing. Your numbers, citations and "
           "links are checked after every rewrite, and every change is shown in a report.")

with st.sidebar:
    st.header("Settings")
    backend_name = st.radio("Engine", ["ollama", "openai", "none"],
                            format_func={"ollama": "Local model (Ollama, free)",
                                         "openai": "OpenAI-compatible API",
                                         "none": "Rules only (no model)"}.get)
    model, key, base = None, None, None
    if backend_name == "ollama":
        model = st.text_input("Ollama model", "llama3.1:8b")
    elif backend_name == "openai":
        model = st.text_input("Model", "gpt-4o-mini")
        key = st.text_input("API key", type="password", value=os.environ.get("OPENAI_API_KEY", ""))
        base = st.text_input("Base URL", os.environ.get("OPENAI_BASE_URL", "https://api.openai.com/v1"))
    tone = st.selectbox("Tone", list(TONES), index=0)
    use_rules = st.checkbox("Clean up stock phrases (delve, leverage, furthermore …)", value=True)

upload = st.file_uploader("Document", type=["docx", "pdf", "txt", "md"])
if upload and st.button("Humanize", type="primary"):
    with tempfile.TemporaryDirectory() as tmp:
        src = Path(tmp) / upload.name
        src.write_bytes(upload.getvalue())
        try:
            kw = {"api_key": key, "base_url": base} if backend_name == "openai" else {}
            backend = make_backend(backend_name, model, **kw)
        except Exception as exc:
            st.error(str(exc))
            st.stop()
        bar = st.progress(0.0, text="Starting …")
        agent = HumanizerAgent(backend, tone, use_rules,
                               progress=lambda k, n: bar.progress(k / n, text=f"Paragraph {k} of {n}"))
        try:
            res = agent.run(src)
        except Exception as exc:
            st.error(f"Failed: {exc}")
            st.stop()
        bar.empty()
        methods = {}
        for r in res.results:
            methods[r.method] = methods.get(r.method, 0) + 1
        st.success(f"Done in {res.seconds} s — " + ", ".join(f"{v} {k}" for k, v in methods.items()))
        c1, c2, c3 = st.columns(3)
        c1.metric("Stock phrases", res.after["stock_phrases"], res.after["stock_phrases"] - res.before["stock_phrases"],
                  delta_color="inverse")
        c2.metric("Avg sentence length", res.after["avg_sentence_words"],
                  round(res.after["avg_sentence_words"] - res.before["avg_sentence_words"], 1), delta_color="off")
        c3.metric("Passive constructions", res.after["passive_constructions"],
                  res.after["passive_constructions"] - res.before["passive_constructions"], delta_color="inverse")
        st.download_button("Download edited document (.docx)", res.output_path.read_bytes(),
                           file_name=res.output_path.name)
        st.download_button("Download change report (.html)", res.report_path.read_bytes(),
                           file_name=res.report_path.name)
        st.subheader("Changes")
        for r in res.results:
            if r.final != r.original:
                with st.expander(f"Paragraph {r.index + 1} · {r.method}"):
                    st.markdown("**Before**")
                    st.write(r.original)
                    st.markdown("**After**")
                    st.write(r.final)
                    for n in r.notes:
                        st.caption(n)
st.divider()
st.caption("Read every change before you submit or send the document. Follow your university's or employer's "
           "rules on using AI tools.")
