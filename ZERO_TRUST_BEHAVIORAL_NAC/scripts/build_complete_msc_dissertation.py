from pathlib import Path
from copy import deepcopy
import sys
import zipfile

RUNTIME = Path(__file__).resolve().parents[1] / ".tmp-docx-runtime"
sys.path.insert(0, str(RUNTIME))

from docx import Document
from docx.enum.text import WD_BREAK
from docx.oxml.ns import qn


ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "deliverables" / "Zero_Trust_NAC_MSc_Chapters_1_to_3.docx"
APPEND = ROOT / "deliverables" / "Zero_Trust_NAC_MSc_Chapters_4_and_5.docx"
OUTPUT = ROOT / "deliverables" / "Zero_Trust_NAC_MSc_Dissertation_Chapters_1_to_5.docx"


def paragraph_text(element):
    if element.tag != qn("w:p"):
        return ""
    return "".join(element.xpath(".//w:t/text()")).strip()


def strip_body_from_marker(doc, marker):
    body = doc._element.body
    for child in list(body):
        if child.tag == qn("w:p") and paragraph_text(child).upper() == marker:
            found = False
            for candidate in list(body):
                if candidate is child:
                    found = True
                if found and candidate.tag != qn("w:sectPr"):
                    body.remove(candidate)
            return
    raise ValueError(f"Marker not found: {marker}")


def append_chapter_body(target, source):
    target_body = target._element.body
    source_body = source._element.body
    copy_started = False
    for child in list(source_body):
        if child.tag == qn("w:p") and paragraph_text(child).upper() == "CHAPTER FOUR":
            copy_started = True
        if copy_started and child.tag == qn("w:p") and paragraph_text(child).upper() == "REFERENCES":
            break
        if copy_started and child.tag != qn("w:sectPr"):
            target_body.insert(len(target_body) - 1, deepcopy(child))


def structural_check(path):
    doc = Document(path)
    headers_empty = all(not "".join(p.text for p in section.header.paragraphs).strip() for section in doc.sections)
    footers_empty = all(not "".join(p.text for p in section.footer.paragraphs).strip() for section in doc.sections)
    with zipfile.ZipFile(path) as zf:
        names = set(zf.namelist())
    comments = any("comments" in name for name in names)
    text = "\n".join(p.text for p in doc.paragraphs)
    print(f"paragraphs={len(doc.paragraphs)} tables={len(doc.tables)} headers_empty={headers_empty} footers_empty={footers_empty} has_comments={comments}")
    assert headers_empty and footers_empty and not comments
    assert text.count("CHAPTER FOUR") == 1
    assert text.count("CHAPTER FIVE") == 1
    assert text.count("REFERENCES") == 1


def main():
    if not BASE.exists() or not APPEND.exists():
        raise FileNotFoundError("Expected Chapter One to Three and Chapter Four and Five source documents.")
    doc = Document(BASE)
    strip_body_from_marker(doc, "REFERENCES")
    p = doc.add_paragraph()
    p.add_run().add_break(WD_BREAK.PAGE)
    source = Document(APPEND)
    append_chapter_body(doc, source)

    # Preserve one unified bibliography from the original Chapters One to Three document.
    ref_source = Document(BASE)
    ref_started = False
    target_body = doc._element.body
    for child in list(ref_source._element.body):
        if child.tag == qn("w:p") and paragraph_text(child).upper() == "REFERENCES":
            ref_started = True
        if ref_started and child.tag != qn("w:sectPr"):
            target_body.insert(len(target_body) - 1, deepcopy(child))

    doc.core_properties.title = "Development of a Zero Trust Network Access Control System Using Machine Learning Based Behavioral Authentication"
    doc.core_properties.author = "Oso Akinyemi Seun"
    doc.core_properties.comments = ""
    doc.save(OUTPUT)
    structural_check(OUTPUT)
    print(OUTPUT)


if __name__ == "__main__":
    main()
