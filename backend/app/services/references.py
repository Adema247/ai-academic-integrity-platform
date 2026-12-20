"""Reference and link verification (FR: reference checker, Alina).

For every entry of the reference list:
  1. If it contains a DOI, look the DOI up in Crossref and compare the registered title with
     the entry text ("Verified" / "Mismatch" / "Not verified").
  2. Otherwise search Crossref by the whole citation string, then OpenAlex, and accept the best
     hit only when its title is found in the entry ("Verified" / "Partly matching").
  3. Nothing found -> "Not verified". This is never reported as "fabricated": books, local
     standards and grey literature are often missing from both databases.

Every link in the report is requested over HTTP: < 400 -> "Reachable", >= 400 -> "Broken",
network error -> "Not verified". Links to private, loopback or link-local addresses are not
requested at all (server-side request forgery protection) and get "Not checked".

Output rows have the format the PDF report expects: [item, status, evidence].
"""
from __future__ import annotations

import ipaddress
import re
import socket
from urllib.parse import quote, urlparse

import httpx

DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>]+)", re.I)
WORD_RE = re.compile(r"[^\W_]+", re.UNICODE)
STOP = set("the a an of and in on for to with by from at as is are its into via de la".split())

CROSSREF = "https://api.crossref.org/works"
OPENALEX = "https://api.openalex.org/works"
USER_AGENT = "AIP-reference-checker/0.3 (academic integrity platform; research prototype)"

MAX_REFERENCES = 60
MAX_LINKS = 60


def _words(s: str) -> list[str]:
    return [w for w in WORD_RE.findall(s.lower()) if len(w) > 2 and w not in STOP]


def title_overlap(title: str, citation: str) -> float:
    """Share of the significant words of `title` that occur in `citation` (0..1)."""
    tw = _words(title)
    if not tw:
        return 0.0
    cw = set(_words(citation))
    return sum(1 for w in tw if w in cw) / len(tw)


def clean_doi(doi: str) -> str:
    return doi.rstrip(".,;)]}").lower()


def is_public_http_url(url: str) -> bool:
    """True only for http(s) URLs whose host resolves to public addresses."""
    try:
        p = urlparse(url)
    except ValueError:
        return False
    if p.scheme not in ("http", "https") or not p.hostname:
        return False
    try:
        infos = socket.getaddrinfo(p.hostname, p.port or (443 if p.scheme == "https" else 80))
    except (socket.gaierror, UnicodeError, ValueError):
        return False
    for info in infos:
        ip = ipaddress.ip_address(info[4][0])
        if (ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved
                or ip.is_multicast or ip.is_unspecified):
            return False
    return True


def _first_title(item: dict) -> str:
    t = item.get("title")
    if isinstance(t, list):
        return t[0] if t else ""
    return t or item.get("display_name") or ""


def _year(item: dict) -> str:
    for key in ("published-print", "published-online", "issued", "created"):
        parts = (item.get(key) or {}).get("date-parts") or []
        if parts and parts[0] and parts[0][0]:
            return str(parts[0][0])
    return str(item.get("publication_year") or "")


class ReferenceChecker:
    def __init__(self, client: httpx.Client | None = None, *, url_guard=is_public_http_url,
                 timeout: float = 8.0):
        # Redirects are followed by hand so that every hop passes the address guard.
        self.client = client or httpx.Client(timeout=timeout, follow_redirects=False,
                                             headers={"User-Agent": USER_AGENT})
        self.url_guard = url_guard

    # ---------- references ----------
    def check_reference(self, citation: str) -> list[str]:
        item = citation if len(citation) <= 300 else citation[:297] + "..."
        m = DOI_RE.search(citation)
        try:
            if m:
                return [item, *self._by_doi(clean_doi(m.group(1)), citation)]
            return [item, *self._by_search(citation)]
        except httpx.HTTPError as e:
            return [item, "Not checked", f"Lookup service unavailable ({type(e).__name__}); check manually"]

    def _by_doi(self, doi: str, citation: str) -> tuple[str, str]:
        r = self.client.get(f"{CROSSREF}/{quote(doi, safe='/')}")
        if r.status_code == 404:
            return "Not verified", f"DOI {doi} is not registered in Crossref; check manually"
        r.raise_for_status()
        msg = r.json().get("message", {})
        title = _first_title(msg)
        ov = title_overlap(title, citation)
        if ov >= 0.6:
            return "Verified", f"Crossref: DOI {doi} → \"{title}\" ({_year(msg)})"
        return "Mismatch", (f"DOI {doi} belongs to \"{title}\" ({_year(msg)}), which does not "
                            f"match the citation text (title overlap {ov:.0%})")

    def _by_search(self, citation: str) -> tuple[str, str]:
        best_src, best_title, best_ov, best_year = "", "", 0.0, ""
        r = self.client.get(CROSSREF, params={"query.bibliographic": citation[:500], "rows": 3})
        if r.status_code == 200:
            for it in r.json().get("message", {}).get("items", []):
                t = _first_title(it)
                ov = title_overlap(t, citation)
                if ov > best_ov and len(_words(t)) >= 2:
                    best_src, best_title, best_ov, best_year = "Crossref", t, ov, _year(it)
        if best_ov < 0.8:
            r = self.client.get(OPENALEX, params={"search": citation[:300], "per_page": 3})
            if r.status_code == 200:
                for it in r.json().get("results", []):
                    t = _first_title(it)
                    ov = title_overlap(t, citation)
                    if ov > best_ov and len(_words(t)) >= 2:
                        best_src, best_title, best_ov, best_year = "OpenAlex", t, ov, _year(it)
        if best_ov >= 0.8:
            return "Verified", f"{best_src}: \"{best_title}\" ({best_year})"
        if best_ov >= 0.5:
            return "Partly matching", (f"Closest {best_src} record: \"{best_title}\" ({best_year}); "
                                       f"title overlap {best_ov:.0%}, check authors and year")
        return "Not verified", ("Not found in Crossref or OpenAlex. Books, standards and local "
                                "sources are often missing there; check manually")

    # ---------- links ----------
    def _request(self, method: str, url: str, max_hops: int = 5) -> httpx.Response:
        for _ in range(max_hops + 1):
            if not self.url_guard(url):
                raise PermissionError(url)
            r = self.client.request(method, url)
            if r.is_redirect and r.headers.get("location"):
                url = str(r.url.join(r.headers["location"]))
                continue
            return r
        raise httpx.TooManyRedirects("too many redirects", request=r.request)

    def check_link(self, url: str) -> list[str]:
        url = url.rstrip(".,;)")
        try:
            r = self._request("HEAD", url)
            if r.status_code in (403, 405, 501) or r.status_code >= 500:
                r = self._request("GET", url)  # many servers reject HEAD
        except PermissionError:
            return [url, "Not checked", "Not a public http(s) address"]
        except httpx.HTTPError as e:
            return [url, "Not verified", f"No response ({type(e).__name__}); the site may be down temporarily"]
        if r.status_code < 400:
            final = str(r.url)
            if urlparse(final).netloc != urlparse(url).netloc:
                return [url, "Redirect", f"HTTP {r.status_code}, redirects to {final}"]
            return [url, "Reachable", f"HTTP {r.status_code}"]
        return [url, "Broken", f"HTTP {r.status_code}"]

    def check(self, references: list[str], links: list[str], dois: list[str]) -> dict:
        refs = [self.check_reference(c) for c in references[:MAX_REFERENCES]]
        cited_dois = {clean_doi(m.group(1)) for c in references for m in DOI_RE.finditer(c)}
        # DOIs found in the body text but missing from the reference list
        extra = [[f"doi:{d}", "Not in bibliography", "DOI appears in the text but not in the reference list"]
                 for d in sorted({clean_doi(d) for d in dois} - cited_dois)]
        seen, link_rows = set(), []
        for u in links:
            u = u.rstrip(".,;)")
            if u in seen or "doi.org/10." in u:  # DOI links are checked as references
                continue
            seen.add(u)
            if len(link_rows) >= MAX_LINKS:
                break
            link_rows.append(self.check_link(u))
        return {"refs": refs, "links": extra + link_rows}


def not_checked(references: list[str], links: list[str], reason: str) -> dict:
    return {"refs": [[c[:300], "Not checked", reason] for c in references[:MAX_REFERENCES]],
            "links": [[u, "Not checked", reason] for u in sorted(set(links))[:MAX_LINKS]]}
