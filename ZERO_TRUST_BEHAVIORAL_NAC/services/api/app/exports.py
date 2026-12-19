"""Privacy-minimised research export artifacts."""

import csv
from hashlib import sha256
from io import StringIO
from pathlib import Path


EXPORT_DIR = Path(__file__).resolve().parents[1] / "model-artifacts" / "exports"


def write_research_manifest(
    job_id: str, rows: list[dict[str, str | int]], directory: Path = EXPORT_DIR
) -> dict[str, str | int]:
    """Write pseudonymous metadata only; behavioural feature vectors never export here."""
    directory.mkdir(parents=True, exist_ok=True)
    filename = f"research-manifest-{job_id}.csv"
    destination = (directory / filename).resolve()
    if directory.resolve() not in destination.parents:
        raise ValueError("invalid export destination")
    buffer = StringIO(newline="")
    writer = csv.DictWriter(
        buffer,
        fieldnames=[
            "pseudonym",
            "enrollment_state",
            "eligible_non_synthetic_window_count",
            "data_classification",
        ],
        lineterminator="\n",
    )
    writer.writeheader()
    writer.writerows(rows)
    payload = buffer.getvalue().encode("utf-8")
    destination.write_bytes(payload)
    return {
        "artifact_name": filename,
        "artifact_hash": sha256(payload).hexdigest(),
        "row_count": len(rows),
    }


def load_export(filename: str, expected_hash: str, directory: Path = EXPORT_DIR) -> Path:
    candidate = (directory / filename).resolve()
    if directory.resolve() not in candidate.parents or not candidate.is_file():
        raise ValueError("export artifact is unavailable")
    if sha256(candidate.read_bytes()).hexdigest() != expected_hash:
        raise ValueError("export artifact integrity verification failed")
    return candidate
