import pytest
from backend.services import preprocessing as pp
from conftest import png_bytes

def test_valid_png():
    img, q = pp.validate_upload("a.png", png_bytes()); assert q["usable"] and img.size == (256, 256)
def test_unsupported_ext():
    with pytest.raises(pp.InvalidImage): pp.validate_upload("a.exe", b"abc")
def test_corrupted():
    with pytest.raises(pp.InvalidImage): pp.validate_upload("a.png", b"not an image at all")
def test_empty():
    with pytest.raises(pp.InvalidImage): pp.validate_upload("a.png", b"")
def test_blank_flagged(): assert not pp.validate_upload("a.png", png_bytes(flat=True))[1]["usable"]
def test_colour_photo_flagged(): assert not pp.validate_upload("a.png", png_bytes(color=True))[1]["usable"]
def test_model_array_shape():
    img, _ = pp.validate_upload("a.png", png_bytes()); assert pp.to_model_array(img).shape == (3, 224, 224)
