import pytest
from app.analytics.anpr_normalization import (
    normalize_plate_text,
    validate_indian_format,
    mask_plate,
    apply_confidence_label
)

def test_normalize_standard_plate():
    assert normalize_plate_text("KA 01 AB 1234") == "KA01AB1234"

def test_normalize_with_spaces():
    assert normalize_plate_text("  MH 12   DE 1433  ") == "MH12DE1433"
    assert normalize_plate_text("DL 1 C AA 1111") == "DL1CAA1111"

def test_normalize_special_chars():
    assert normalize_plate_text("TN-09-CQ-8989") == "TN09CQ8989"
    assert normalize_plate_text("UP.16.AB.1234") == "UP16AB1234"
    assert normalize_plate_text("RJ#14!CD@1234") == "RJ14CD1234"

def test_validate_indian_format_standard():
    assert validate_indian_format("KA01AB1234") is True
    assert validate_indian_format("MH12DE1433") is True
    assert validate_indian_format("DL1CAA1111") is True

def test_validate_indian_format_defence():
    assert validate_indian_format("03D153274M") is True  # Broad arrow format mock
    # Depending on exact implementation, this should pass if defence formats are supported

def test_validate_non_standard():
    assert validate_indian_format("INVALID123") is False
    assert validate_indian_format("BOSS") is False

def test_plate_masking():
    assert mask_plate("KA01AB1234") == "KA01****34"
    assert mask_plate("DL1CAA1111") == "DL1C****11"
    assert mask_plate("SHORT") == "*****" # Fallback for short plates

def test_low_confidence_label():
    assert apply_confidence_label("KA01AB1234", 0.95) == "KA01AB1234"
    assert apply_confidence_label("KA01AB1234", 0.60, threshold=0.85) == "KA01AB1234 (VERIFY)"
