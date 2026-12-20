import httpx

from app.services.references import ReferenceChecker, title_overlap

CROSSREF_DOI = {
    "10.1000/sample.123": {"title": ["Learning analytics in practice"],
                           "issued": {"date-parts": [[2021]]}},
    "10.1000/other.9": {"title": ["Protein folding in deep sea fish"],
                        "issued": {"date-parts": [[2019]]}},
}


def handler(request: httpx.Request) -> httpx.Response:
    url = str(request.url)
    if url.startswith("https://api.crossref.org/works/"):
        doi = url.split("/works/", 1)[1]
        if doi in CROSSREF_DOI:
            return httpx.Response(200, json={"message": CROSSREF_DOI[doi]})
        return httpx.Response(404)
    if url.startswith("https://api.crossref.org/works"):
        q = request.url.params.get("query.bibliographic", "")
        items = [{"title": ["AI and assessment in higher education"], "issued": {"date-parts": [[2020]]}}] \
            if "assessment" in q else [{"title": ["Unrelated thing entirely"]}]
        return httpx.Response(200, json={"message": {"items": items}})
    if url.startswith("https://api.openalex.org/works"):
        return httpx.Response(200, json={"results": []})
    if url == "https://ok.example/page":
        return httpx.Response(200)
    if url == "https://moved.example/":
        return httpx.Response(301, headers={"location": "https://ok.example/page"})
    if url == "https://moved.example/to-internal":
        return httpx.Response(302, headers={"location": "http://127.0.0.1/admin"})
    if url == "https://gone.example/x":
        return httpx.Response(404)
    raise httpx.ConnectError("down", request=request)


def checker():
    guard = lambda u: u.startswith("https://") and "127.0.0.1" not in u  # noqa: E731
    return ReferenceChecker(httpx.Client(transport=httpx.MockTransport(handler)), url_guard=guard)


def test_title_overlap():
    assert title_overlap("Learning analytics in practice", "Smith (2021). Learning analytics in practice.") == 1
    assert title_overlap("Protein folding", "Learning analytics") == 0


def test_reference_statuses():
    c = checker()
    assert c.check_reference("Smith, J. (2021). Learning analytics in practice. "
                             "https://doi.org/10.1000/sample.123")[1] == "Verified"
    assert c.check_reference("Smith, J. (2021). Learning analytics. doi:10.1000/other.9")[1] == "Mismatch"
    assert c.check_reference("Lee (2022). Something. 10.1000/missing.1")[1] == "Not verified"
    assert c.check_reference("Kim, A. (2020). AI and assessment in higher education. J. Educ.")[1] == "Verified"
    row = c.check_reference("Nurlanova, A. Local methodology handbook, Astana, 2019.")
    assert row[1] == "Not verified" and "fabricated" not in row[2].lower()


def test_links_and_ssrf_guard():
    c = checker()
    assert c.check_link("https://ok.example/page")[1] == "Reachable"
    assert c.check_link("https://moved.example/")[1] == "Redirect"
    assert c.check_link("https://gone.example/x")[1] == "Broken"
    assert c.check_link("https://down.example/")[1] == "Not verified"
    assert c.check_link("http://127.0.0.1:8000/users")[1] == "Not checked"
    # a public page that redirects to an internal address is not followed
    assert c.check_link("https://moved.example/to-internal")[1] == "Not checked"


def test_check_reports_dois_missing_from_bibliography():
    out = checker().check(["Smith (2021). Learning analytics in practice. doi:10.1000/sample.123"],
                          ["https://ok.example/page", "https://doi.org/10.1000/sample.123"],
                          ["10.1000/sample.123", "10.5555/only.in.text"])
    assert [r[1] for r in out["refs"]] == ["Verified"]
    assert ["doi:10.5555/only.in.text", "Not in bibliography"] == out["links"][0][:2]
    assert [r[0] for r in out["links"][1:]] == ["https://ok.example/page"]  # doi.org link not re-checked
