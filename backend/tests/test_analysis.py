import numpy as np

from app.services.detection import analyze_text, body_paragraphs, segment

from .conftest import make_docx

PROSE = ("Students used the survey tool in class and we noticed that many of them answered quickly "
         "without reading the questions, which surprised our group a little bit honestly. ")


class FakeDetector:
    """AI probability grows with the share of the word 'furthermore' in a segment."""

    def predict_proba(self, texts, langs):
        out = []
        for t in texts:
            ai = min(0.95, 0.05 + 3 * t.lower().count("furthermore") / max(len(t.split()), 1) * 10)
            out.append([1 - ai, ai * 0.4, ai * 0.6])
        return np.array(out)


def test_body_stops_at_references_and_skips_captions():
    paras = ["Title", PROSE, "Figure 1. Results of the survey", "https://x.org", "References", PROSE]
    assert body_paragraphs(paras) == [PROSE.strip()]


def test_segments_cover_all_words():
    paras = [PROSE * 3] * 6
    segs = segment(paras)
    assert sum(s.words for s in segs) == sum(len(p.split()) for p in paras)
    assert all(s.words <= 400 for s in segs)


def test_no_model_never_invents_a_score():
    out = analyze_text([PROSE * 5], "en", detector=None)
    assert out["analysis"] == "model_not_configured" and "probs" not in out


def test_document_estimate_and_flagged_fragments():
    human = [PROSE * 3] * 3
    ai = ["Furthermore, the results furthermore show furthermore a clear trend. " * 12]
    out = analyze_text(human + ai, "en", detector=FakeDetector(), threshold=0.5)
    assert out["analysis"] == "done" and sum(out["probs"]) == 100
    assert len(out["fragments"]) == 1 and "Furthermore" in out["fragments"][0][0]
    assert out["fragments"][0][1] == 3  # AI + humanizer is the larger AI class here
    assert out["predicted"] == "human"


def test_too_short():
    assert analyze_text(["Short text only here with few words in it."], "en",
                        detector=FakeDetector())["analysis"] == "too_short"


def test_upload_fills_report_and_reanalysis(client, world, monkeypatch):
    import app.services.detection as det
    monkeypatch.setattr(det, "load_detector", lambda: FakeDetector())
    doc = make_docx(["Report"] + [PROSE * 3] * 3 + ["References",
                    "Smith, J. (2021). Learning analytics in practice. https://doi.org/10.1000/x.1"])
    r = client.post("/submissions", headers=world["teacher"], data={"student_id": world["s1"]["id"]},
                    files={"file": ("aruzhan.docx", doc)})
    sid = r.json()["results"][0]["submission_id"]
    rep = [x for x in client.get("/reports", headers=world["teacher"]).json() if x["submission_id"] == sid][0]
    p = rep["payload"]
    assert p["analysis"] == "done" and len(p["probs"]) == 3
    assert p["refs"][0][1] == "Not checked"  # online checks disabled in tests
    r = client.post(f"/submissions/{sid}/analyze", headers=world["teacher"])
    assert r.status_code == 200 and r.json()["payload"]["analysis"] == "done"
    assert client.post(f"/submissions/{sid}/analyze", headers=world["h1"]).status_code == 403
    pdf = client.get(f"/reports/{rep['id']}/pdf", headers=world["teacher"])
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
