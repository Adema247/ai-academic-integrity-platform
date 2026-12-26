"""Extraction of text, references, links, figures and tables from DOCX and PDF files.

Output is an "extraction summary" (FR-02): what was found and what could not be
extracted. Scanned PDFs without a text layer are rejected (scope, section 6.4).
"""
import io
import re
import zipfile
from dataclasses import dataclass, field

URL_RE = re.compile(r"https?://[^\s)\]>\"']+")
DOI_RE = re.compile(r"\b10\.\d{4,9}/[^\s\"<>]+", re.I)
FIG_RE = re.compile(r"^\s*(Figure|Fig\.|Рисунок|Рис\.|Сурет)\s*(\d+)", re.I)
TABLE_CAP_RE = re.compile(r"^\s*(Table|Таблица|Кесте)\s*(\d+)", re.I)
REF_HEAD_RE = re.compile(
    r"^\s*(\d+\.?\s*)?(references|bibliography|список (использованной )?литературы|"
    r"список источников|литература|пайдаланылған әдебиеттер)\s*$", re.I)


# start of a numbered / bracketed reference entry: "[3] ...", "3. Smith", "3) ..."
REF_ENTRY_RE = re.compile(r"^\s*(\[\d{1,3}\]|\d{1,3}[.)]\s+[A-ZА-ЯЁӘҒҚҢӨҰҮҺІ])")


class ParseError(ValueError):
    pass


@dataclass
class Extraction:
    text: str = ""
    paragraphs: list[str] = field(default_factory=list)
    references: list[str] = field(default_factory=list)
    links: list[str] = field(default_factory=list)
    dois: list[str] = field(default_factory=list)
    figure_captions: list[str] = field(default_factory=list)
    table_captions: list[str] = field(default_factory=list)
    tables: list[list[list[str]]] = field(default_factory=list)
    images: int = 0
    hyperlinks: list[str] = field(default_factory=list)  # link targets that are not visible text
    warnings: list[str] = field(default_factory=list)

    def summary(self) -> dict:
        return {
            "characters": len(self.text),
            "paragraphs": len(self.paragraphs),
            "references": self.references,
            "links": sorted(set(self.links)),
            "dois": sorted(set(self.dois)),
            "figure_captions": self.figure_captions,
            "table_captions": self.table_captions,
            "tables": self.tables,
            "images": self.images,
            "warnings": self.warnings,
        }


def detect_language(text: str) -> str:
    """Very light heuristic until Ademi's model provides language ID.

    Kazakh-specific Cyrillic letters -> kk; Cyrillic -> ru; Latin -> en.
    """
    sample = text[:20000]
    kz = len(re.findall(r"[әғқңөұүһіӘҒҚҢӨҰҮҺІ]", sample))
    cyr = len(re.findall(r"[а-яёА-ЯЁ]", sample))
    lat = len(re.findall(r"[a-zA-Z]", sample))
    if cyr + lat == 0:
        return "unknown"
    if cyr >= lat:
        return "kk" if kz / max(cyr, 1) > 0.01 else "ru"
    return "en"


def _post_process(ex: Extraction) -> Extraction:
    ex.text = "\n".join(ex.paragraphs)
    ex.links = URL_RE.findall(ex.text) + ex.hyperlinks
    ex.dois = [d.rstrip(".,;") for d in DOI_RE.findall(ex.text)]
    in_refs = False
    for p in ex.paragraphs:
        if REF_HEAD_RE.match(p):
            in_refs = True
            continue
        if FIG_RE.match(p):
            ex.figure_captions.append(p.strip())
        elif TABLE_CAP_RE.match(p):
            ex.table_captions.append(p.strip())
        elif in_refs and len(p.strip()) > 15:
            ex.references.append(p.strip())
    if not ex.references:
        ex.warnings.append("No reference list heading found")
    return ex


def parse_docx(data: bytes) -> Extraction:
    import docx  # python-docx

    try:
        d = docx.Document(io.BytesIO(data))
    except Exception as e:  # corrupt file
        raise ParseError(f"Cannot open DOCX: {e}") from e
    ex = Extraction()
    ex.paragraphs = [p.text for p in d.paragraphs if p.text.strip()]
    for t in d.tables:
        ex.tables.append([[c.text.strip() for c in row.cells] for row in t.rows])
    ex.images = len(d.inline_shapes)
    # hyperlinks are stored as relationships, not in paragraph text; they are checked as links
    # but never added to the paragraphs (they would land after the reference list)
    for rel in d.part.rels.values():
        if "hyperlink" in rel.reltype and rel.is_external:
            ex.hyperlinks.append(rel.target_ref)
    return _post_process(ex)


def parse_pdf(data: bytes) -> Extraction:
    import pymupdf

    try:
        doc = pymupdf.open(stream=data, filetype="pdf")
    except Exception as e:
        raise ParseError(f"Cannot open PDF: {e}") from e
    ex = Extraction()
    for page in doc:
        for b in page.get_text("blocks"):
            ex.paragraphs += _split_block(b[4])
        ex.images += len(page.get_images())
        ex.hyperlinks += [l["uri"] for l in page.get_links() if l.get("uri")]
    if sum(len(p) for p in ex.paragraphs) < 50:
        raise ParseError("PDF has no text layer (scanned document); not supported in v1")
    ex.warnings.append("PDF tables are extracted as text blocks only")
    return _post_process(ex)


def _split_block(block: str) -> list[str]:
    """A PDF text block can hold a heading together with the paragraphs after it
    ("References\n[1] ...\n[2] ..."). Lines that are headings, captions or start a new
    reference entry become separate paragraphs; other lines are joined (soft line breaks)."""
    out: list[str] = []
    cur: list[str] = []
    for line in (l.strip() for l in block.splitlines()):
        if not line:
            continue
        starts_new = bool(REF_HEAD_RE.match(line) or FIG_RE.match(line) or TABLE_CAP_RE.match(line)
                          or REF_ENTRY_RE.match(line))
        if starts_new and cur:
            out.append(" ".join(cur))
            cur = []
        cur.append(line)
        if REF_HEAD_RE.match(line):  # a heading is a paragraph of its own
            out.append(" ".join(cur))
            cur = []
    if cur:
        out.append(" ".join(cur))
    return [re.sub(r"(\w)- (\w)", r"\1\2", p) for p in out]  # undo hyphenation at line ends


def parse_txt(data: bytes) -> Extraction:
    for enc in ("utf-8-sig", "cp1251"):
        try:
            text = data.decode(enc)
            break
        except UnicodeDecodeError:
            continue
    else:
        raise ParseError("Cannot decode TXT file; save it as UTF-8")
    ex = Extraction()
    ex.paragraphs = [p.strip().replace("\n", " ") for p in re.split(r"\n\s*\n|\r\n\s*\r\n", text) if p.strip()]
    if len(ex.paragraphs) <= 2:  # one line per paragraph
        ex.paragraphs = [l.strip() for l in text.splitlines() if l.strip()]
    if sum(len(p) for p in ex.paragraphs) < 50:
        raise ParseError("Text file is empty or too short")
    return _post_process(ex)


SUPPORTED = {".docx": parse_docx, ".pdf": parse_pdf, ".txt": parse_txt}


def parse_file(filename: str, data: bytes) -> Extraction:
    ext = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if ext not in SUPPORTED:
        raise ParseError(f"Unsupported file type '{ext or filename}'. Use DOCX, PDF or TXT.")
    return SUPPORTED[ext](data)


def iter_zip(data: bytes, max_files: int = 200):
    """Yield (name, bytes) for DOCX/PDF entries of a ZIP batch; skip folders and junk."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise ParseError("Corrupt ZIP archive") from e
    names = [n for n in zf.namelist() if not n.endswith("/") and "__MACOSX" not in n]
    if len(names) > max_files:
        raise ParseError(f"ZIP contains {len(names)} files; limit is {max_files}")
    for n in names:
        if zf.getinfo(n).file_size > 50 * 1024 * 1024:
            raise ParseError(f"{n}: file too large inside ZIP")
        yield n.rsplit("/", 1)[-1], zf.read(n)
