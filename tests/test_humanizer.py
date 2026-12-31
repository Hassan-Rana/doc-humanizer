import re
import sys
from pathlib import Path

import pytest
from docx import Document

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from examples.make_sample import build  # noqa: E402
from humanizer import HumanizerAgent, documents, guard, rules  # noqa: E402
from humanizer.llm import Backend, clean_output  # noqa: E402


class FakeModel(Backend):
    """Stands in for a language model: simplifies wording, or misbehaves on purpose."""
    name = "fake"

    def __init__(self, mode="good"):
        self.mode, self.calls = mode, 0

    def rewrite(self, paragraph, tone, temperature=0.7):
        self.calls += 1
        if self.mode == "drop_number":
            return re.sub(r"\d+", "", paragraph, count=1)
        if self.mode == "chatty":
            return "Here is the rewritten paragraph:\n" + paragraph
        if self.mode == "error":
            raise ConnectionError("model not running")
        return paragraph.replace("This report", "We")


@pytest.fixture()
def sample(tmp_path):
    p = tmp_path / "sample.docx"
    build(p)
    return p


def test_rules_remove_stock_phrases_and_keep_facts():
    text = ("In today's fast-paced world, it is important to note that we delve into 12 datasets. "
            "Furthermore, the model leverages a wide range of features (Smith, 2020).")
    out, changes = rules.apply_rules(text)
    assert rules.count_tells(out) < rules.count_tells(text)
    assert out.startswith("We examine 12 datasets. The model uses")
    assert "(Smith, 2020)" in out and "uses many features" in out
    assert len(changes) >= 5


def test_rules_keep_number_ranges_and_capitalise():
    out, _ = rules.apply_rules("Data from 2019–2023 — collected daily. needless to say, it matters.")
    assert "2019–2023" in out and "—" not in out


@pytest.mark.parametrize("bad,problem", [
    ("Accuracy was high.", "numbers missing"),
    ("Accuracy was 92% and 5 more.", "new numbers"),
    ("Accuracy was 92% (Jones, 2021).", "citations"),
])
def test_guard_catches_changes_of_fact(bad, problem):
    v = guard.check("Accuracy was 92% (Smith, 2020).", bad)
    assert not v.ok and any(problem in p for p in v.problems)


def test_guard_accepts_faithful_rewrite():
    assert guard.check("The model reached 92% accuracy on 1,200 images [3].",
                       "On 1,200 images, the model was 92% accurate [3].").ok


def test_clean_output_strips_preamble_and_quotes():
    assert clean_output('Here is the rewrite:\n"Plain text."') == "Plain text."


def test_docx_skips_headings_references_and_tables(sample):
    _, blocks = documents.read_docx(sample)
    editable = [b.text for b in blocks if b.editable]
    assert len(editable) == 4                                   # the four body paragraphs
    assert not any(b.editable for b in blocks if b.text.startswith("[1]"))   # reference list
    assert not any(b.editable for b in blocks if b.kind == "cell")           # table cells


def test_rules_only_run_preserves_structure(sample, tmp_path):
    res = HumanizerAgent(backend=None).run(sample, tmp_path / "out.docx")
    out = Document(str(res.output_path))
    assert [p.style.name for p in out.paragraphs] == [p.style.name for p in Document(str(sample)).paragraphs]
    assert out.tables[0].cell(1, 1).text == "14.2"
    assert res.after["stock_phrases"] < res.before["stock_phrases"]
    assert res.report_path.exists() and "<del>" in res.report_path.read_text()


def test_model_rewrite_is_used_when_it_passes_checks(sample, tmp_path):
    res = HumanizerAgent(FakeModel("good")).run(sample, tmp_path / "out.docx")
    assert all(r.method == "model" for r in res.results)
    assert any(r.final.startswith("We ") for r in res.results)


@pytest.mark.parametrize("mode", ["drop_number", "chatty"])
def test_bad_model_output_falls_back_to_rules(sample, tmp_path, mode):
    model = FakeModel(mode)
    res = HumanizerAgent(model).run(sample, tmp_path / "out.docx")
    numbered = [r for r in res.results if re.search(r"\d", r.original)]
    assert numbered and all(r.method.startswith("rules") for r in numbered)
    assert all(any("rejected" in n for n in r.notes) for r in numbered)
    for r in numbered:      # every number survives
        assert sorted(re.findall(r"\d+", r.original)) == sorted(re.findall(r"\d+", r.final))


def test_model_error_does_not_crash(sample, tmp_path):
    res = HumanizerAgent(FakeModel("error")).run(sample, tmp_path / "out.docx")
    assert all("model error" in " ".join(r.notes) for r in res.results)


def test_pdf_lines_are_joined_into_paragraphs():
    lines = [("1. Introduction", 14, 0), ("Urban air pollution is a serious and grow-", 10, 20),
             ("ing problem in many European cities today.", 10, 3), ("It affects health.", 10, 3),
             ("A second paragraph starts after a larger gap and continues", 10, 12),
             ("on the next line with more words.", 10, 3), ("", 0, 99)]
    blocks = documents._lines_to_blocks(lines)
    texts = [b.text for b in blocks]
    assert texts[0] == "1. Introduction" and blocks[0].style == "Heading"
    assert "growing problem" in texts[1] and texts[1].endswith("It affects health.")
    assert texts[2].startswith("A second paragraph")


def test_pdf_end_to_end(tmp_path):
    reportlab = pytest.importorskip("reportlab")  # noqa: F841
    from reportlab.lib.pagesizes import A4
    from reportlab.platypus import Paragraph, SimpleDocTemplate
    from reportlab.lib.styles import getSampleStyleSheet
    pdf = tmp_path / "in.pdf"
    ss = getSampleStyleSheet()
    SimpleDocTemplate(str(pdf), pagesize=A4).build([
        Paragraph("Results", ss["Heading1"]),
        Paragraph("Furthermore, the robust pipeline leverages a wide range of features in order to reach "
                  "91% accuracy on 300 test images, which underscores its value.", ss["BodyText"])])
    res = HumanizerAgent(None).run(pdf, tmp_path / "out.docx")
    text = " ".join(p.text for p in Document(str(res.output_path)).paragraphs)
    assert "91%" in text and "300" in text and "leverages" not in text


def test_guard_catches_digits_inside_terms():
    v = guard.check("PM2.5 levels fell in Debrecen.", "PM levels fell in Debrecen.")
    assert not v.ok
