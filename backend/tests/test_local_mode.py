import os
import sys

import pytest

from app.services.parsing import parse_file, parse_pdf

from .conftest import make_docx

PROSE = ("We measured the response time of the service and it was slower than we expected, "
         "so we added an index and checked again. ")


def make_pdf(blocks: list[str]) -> bytes:
    import pymupdf
    doc = pymupdf.open()
    page = doc.new_page()
    y = 60
    for b in blocks:
        rect = pymupdf.Rect(50, y, 550, y + 200)
        page.insert_textbox(rect, b, fontsize=10)
        y += 210
    return doc.tobytes()


def test_pdf_reference_heading_inside_block():
    ex = parse_pdf(make_pdf([PROSE * 3, "References\n[1] Smith J. Learning analytics in practice, 2021.\n"
                                         "[2] Kim A. AI and assessment, Journal of Education, 2020."]))
    assert len(ex.references) == 2 and ex.references[0].startswith("[1] Smith")
    assert all("Smith" not in p for p in ex.paragraphs[: ex.paragraphs.index("References")])


def test_docx_hyperlinks_are_links_not_references():
    import docx
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    d = docx.Document()
    for t in [PROSE, "References", "Smith, J. (2021). Learning analytics in practice."]:
        d.add_paragraph(t)
    d.part.relate_to("https://example.org/hidden-link", RT.HYPERLINK, is_external=True)
    import io
    buf = io.BytesIO()
    d.save(buf)
    ex = parse_file("r.docx", buf.getvalue())
    assert ex.references == ["Smith, J. (2021). Learning analytics in practice."]
    assert "https://example.org/hidden-link" in ex.links


def test_txt_upload_utf8_and_cp1251():
    text = "Мы измерили время ответа сервиса.\n\nПотом добавили индекс и проверили ещё раз, стало быстрее."
    for enc in ("utf-8", "cp1251"):
        ex = parse_file("r.txt", text.encode(enc))
        assert ex.paragraphs[0].startswith("Мы измерили")


def test_same_file_two_students_separate_storage(client, world):
    doc = make_docx([PROSE * 3])
    ids = []
    for s in ("s1", "s2"):
        r = client.post("/submissions", headers=world["teacher"], data={"student_id": world[s]["id"]},
                        files={"file": ("same.docx", doc)})
        ids.append(r.json()["results"][0]["submission_id"])
    paths = [client.get(f"/submissions/{i}", headers=world["teacher"]).json() for i in ids]
    from app.db import SessionLocal
    from app.models import Submission
    db = SessionLocal()
    a, b = (db.get(Submission, i).stored_path for i in ids)
    db.close()
    assert a != b and os.path.exists(a) and os.path.exists(b) and paths


def test_api_prefix_and_meta(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    m = client.get("/api/meta").json()
    assert m["demo"] is False and "demo_login" not in m


ML = os.path.join(os.path.dirname(__file__), "..", "..", "ml")


@pytest.mark.skipif(not os.path.isdir(ML), reason="ml/ not available")
def test_ensemble_detector_explains_and_scores():
    pytest.importorskip("xgboost")
    pytest.importorskip("sklearn")
    sys.path.insert(0, os.path.abspath(ML))
    from aip_ml.models.ensemble import EnsembleDetector
    from aip_ml.synth import synthetic_corpus

    from app.services.detection import analyze_text
    recs = synthetic_corpus(n_per_topic=4, seed=1, langs=("en", "ru"))
    cols = lambda rs: ([r.text for r in rs], [r.lang for r in rs], [r.label for r in rs])  # noqa: E731
    det = EnsembleDetector().fit(cols(recs[::2]), cols(recs[1::2]))
    ai_texts = [r.text for r in recs if r.label == "ai" and r.lang == "ru"][:2]
    out = analyze_text(ai_texts, "ru", detector=det)
    assert out["analysis"] == "done" and out["ai_total"] + out["human_total"] == 100
    assert out["ai_total"] > 50 and out["fragments"] and "AI" in out["fragments"][0][2]
