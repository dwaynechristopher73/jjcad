"""The sample part behind ``python -m jjcad --sample``."""

from jjcad.api import API_VERSION
from jjcad.core.sample import SAMPLE_EDGE, sample_document


def test_sample_document_is_the_phase0_box_with_fillet(registry):
    doc = sample_document(registry)
    assert [f.type_name for f in doc.features] == ["Box", "Fillet"]
    names = doc.bodies["Body1"].names
    assert "F:Box1:top" in names and "F:Fillet1:Box1:front+Box1:top" in names
    assert SAMPLE_EDGE not in names  # consumed by the fillet


def test_api_version_is_1_2():
    assert API_VERSION == "1.2.0"
