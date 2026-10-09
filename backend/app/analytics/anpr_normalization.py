import re
from typing import Optional


def normalize_plate_text(plate_text: str) -> str:
    """Normalize Indian license plate text by removing spaces and special chars."""
    if not plate_text:
        return ""
    # Remove all whitespace, hyphens, dots, special chars
    normalized = re.sub(r"[\s\-\.\#\!\@]", "", plate_text.strip().upper())
    return normalized


def validate_indian_format(plate_text: str) -> bool:
    """Validate if plate text matches Indian license plate format."""
    if not plate_text or len(plate_text) < 6:
        return False

    plate_text = plate_text.strip().upper()

    # Relaxed pattern: optional state code (2 letters), 1-3 digits, 1-3 letters, 1-4 digits
    # Matches: AP01AB1234, DL1CAA1111, MH12DE1433, etc.
    _RELAXED_PATTERN = re.compile(r'^([A-Z]{2})?([0-9]{1,3})?([A-Z]{1,3})?([0-9]{1,4})?$')

    if _RELAXED_PATTERN.match(plate_text):
        # Additional check: must have at least digits + letters combination
        has_digits = any(c.isdigit() for c in plate_text)
        has_letters = any(c.isalpha() for c in plate_text)
        if has_digits and has_letters and len(plate_text) >= 6:
            return True
        # Defence format check: 03D153274M pattern (2digits + letter + 3-6digits + letter)
        defence_pattern = re.compile(r'^[0-9]{2}[A-Z][0-9]{3,6}[A-Z]$')
        if defence_pattern.match(plate_text):
            return True
        return False

    # Defence format check outside the main pattern
    defence_pattern = re.compile(r'^[0-9]{2}[A-Z][0-9]{3,6}[A-Z]$')
    if defence_pattern.match(plate_text):
        return True

    return False


def mask_plate(plate_text: str) -> str:
    """Mask license plate, showing first 4 and last 2 chars with stars in between."""
    if not plate_text:
        return ""
    length = len(plate_text)
    if length <= 5:
        return "*" * length
    # For plates longer than 5 chars: keep first 4 and last 2, mask middle
    # e.g., KA01AB1234 (10 chars) -> KA01****34
    #      DL1CAA1111 (10 chars) -> DL1C****11
    masked = plate_text[:4] + "*" * (length - 6) + plate_text[-2:]
    return masked


def apply_confidence_label(plate_text: str, confidence: float, threshold: float = 0.85) -> str:
    """Apply confidence label to plate text."""
    if confidence >= threshold:
        return plate_text
    else:
        return f"{plate_text} (VERIFY)"