"""Apply two narrowly scoped wording corrections to the final report OOXML."""

from pathlib import Path
import shutil
import tempfile
import zipfile


REPORT = Path(__file__).resolve().parents[1] / "FINAL_MENG_RESEARCH_REPORT" / "COMPLETE_MENG_PROJECT_REPORT.docx"
REPLACEMENTS = {
    "single-phase power distribution systems": "three-phase power distribution systems",
    "The present study adopts a simpler ANN–SVM architecture that reduces computational complexity while maintaining reliable fault detection and classification performance in a single-phase distribution network.": "The present study adopts a simpler ANN–SVM architecture that reduces computational complexity while maintaining reliable fault detection and classification performance in a three-phase distribution network.",
}


def main() -> None:
    with zipfile.ZipFile(REPORT, "r") as source:
        document_xml = source.read("word/document.xml").decode("utf-8")
        counts = {old: document_xml.count(old) for old in REPLACEMENTS}
        # These are only the three passages that incorrectly describe the
        # present case study. General literature explanations of single-phase
        # systems must remain untouched.
        expected_counts = {
            "single-phase power distribution systems": 2,
            "The present study adopts a simpler ANN–SVM architecture that reduces computational complexity while maintaining reliable fault detection and classification performance in a single-phase distribution network.": 1,
        }
        if counts != expected_counts:
            raise RuntimeError(f"Expected one occurrence of each target, found: {counts}")
        corrected_xml = document_xml
        for old, new in REPLACEMENTS.items():
            corrected_xml = corrected_xml.replace(old, new)

        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx", dir=REPORT.parent) as handle:
            temporary_report = Path(handle.name)
        try:
            with zipfile.ZipFile(temporary_report, "w", zipfile.ZIP_DEFLATED) as target:
                for item in source.infolist():
                    data = corrected_xml.encode("utf-8") if item.filename == "word/document.xml" else source.read(item.filename)
                    target.writestr(item, data)
            shutil.move(str(temporary_report), str(REPORT))
        finally:
            temporary_report.unlink(missing_ok=True)
    print("Corrected three present-study wording inconsistencies.")


if __name__ == "__main__":
    main()
