"""Builds examples/sample.docx: a short report written in a typical AI-assistant style."""
from pathlib import Path

from docx import Document

PARAS = [
    ("Title", "The Impact of Urban Green Spaces on Air Quality"),
    ("Heading 1", "1. Introduction"),
    (None, "In today's fast-paced world, urban air pollution plays a crucial role in shaping public health outcomes. "
           "It is important to note that cities across Europe are embarking on ambitious programmes to expand green "
           "spaces. Furthermore, these initiatives leverage a wide range of nature-based solutions in order to "
           "underscore the pivotal importance of sustainable urban design."),
    (None, "This report delves into the relationship between tree canopy cover and PM2.5 concentrations in "
           "Debrecen, Hungary. Moreover, it utilizes measurements from 12 monitoring stations collected between "
           "2019 and 2023 [1]. The analysis showcases how a seamless combination of satellite imagery and ground "
           "sensors can facilitate a deeper understanding of the issue."),
    ("Heading 1", "2. Results"),
    (None, "Stations surrounded by more than 30% canopy cover recorded annual mean PM2.5 levels that were 18% lower "
           "than stations with less than 10% cover (Kovács et al., 2021). Additionally, the effect was strongest "
           "during summer months, when leaf area is at its peak — a finding that underscores the seasonal "
           "nature of the benefit."),
    ("Heading 1", "3. Conclusion"),
    (None, "In conclusion, green spaces are a testament to the transformative potential of thoughtful urban "
           "planning. Needless to say, policymakers should prioritize tree planting in order to navigate the "
           "complexities of air quality management in the ever-evolving landscape of European cities."),
    ("Heading 1", "References"),
    (None, "[1] Hungarian Air Quality Network (2024). Annual monitoring report for Hajdú-Bihar county, "
           "stations 1 to 12, available at https://legszennyezettseg.met.hu."),
]


def build(path: Path) -> None:
    doc = Document()
    for style, text in PARAS:
        if style == "Title":
            doc.add_heading(text, 0)
        elif style:
            doc.add_heading(text, 1)
        else:
            doc.add_paragraph(text)
    table = doc.add_table(rows=2, cols=2)
    table.style = "Table Grid"
    for (r, c), v in {(0, 0): "Canopy cover", (0, 1): "Mean PM2.5 (µg/m³)", (1, 0): "> 30 %", (1, 1): "14.2"}.items():
        table.cell(r, c).text = v
    doc.save(str(path))


if __name__ == "__main__":
    build(Path(__file__).with_name("sample.docx"))
    print("wrote examples/sample.docx")
