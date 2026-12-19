import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parents[2] / "services" / "api"))

from app.exports import load_export, write_research_manifest


def test_research_manifest_is_pseudonymous_and_integrity_checked(tmp_path):
    artifact = write_research_manifest(
        "test-job",
        [
            {
                "pseudonym": "P-example",
                "enrollment_state": "active",
                "eligible_non_synthetic_window_count": 3,
                "data_classification": "consent-eligible-research-metadata",
            }
        ],
        directory=tmp_path,
    )
    content = load_export(
        str(artifact["artifact_name"]), str(artifact["artifact_hash"]), directory=tmp_path
    ).read_text(encoding="utf-8")
    assert "P-example" in content
    assert "features" not in content


def test_export_artifact_rejects_path_escape_and_hash_mismatch(tmp_path):
    with pytest.raises(ValueError):
        load_export("../escape.csv", "x", directory=tmp_path)
    artifact = write_research_manifest("test-job", [], directory=tmp_path)
    with pytest.raises(ValueError, match="integrity"):
        load_export(str(artifact["artifact_name"]), "wrong", directory=tmp_path)
