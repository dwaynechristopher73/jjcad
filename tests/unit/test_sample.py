"""The sample part behind ``python -m jjcad --sample``."""

from jjcad.api import API_VERSION
from jjcad.core.sample import SAMPLE_EDGE, sample_document


def test_sample_document_is_the_phase0_box_with_fillet(registry):
    doc = sample_document(registry)
    assert [f.type_name for f in doc.features] == ["Box", "Fillet"]
    names = doc.bodies["Body1"].names
    assert "F:Box1:top" in names and "F:Fillet1:Box1:front+Box1:top" in names
    assert SAMPLE_EDGE not in names  # consumed by the fillet


def test_api_version_is_1_11():
    assert API_VERSION == "1.16.0"


def test_native_handle_capsule_carries_the_handle():
    """OCP's ``WNT_Window(theHandle: capsule)`` needs a PyCapsule holding the
    HWND, not an int (that was the Windows CI failure of run 13)."""
    import ctypes

    from jjcad.ui.viewer.scene import native_handle_capsule

    capsule = native_handle_capsule(0x1234ABCD)
    assert type(capsule).__name__ == "PyCapsule"
    get_pointer = ctypes.pythonapi.PyCapsule_GetPointer
    get_pointer.restype = ctypes.c_void_p
    get_pointer.argtypes = [ctypes.py_object, ctypes.c_char_p]
    assert get_pointer(capsule, None) == 0x1234ABCD
