import re
import numpy as np
import logging
from typing import List, Optional, Dict, Any
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class PlateDetection:
    """Represents a detected license plate."""
    plate_text: str
    confidence: float
    bbox: List[float]  # [x1, y1, x2, y2]
    region: Optional[str] = None  # Indian state code
    vehicle_type: Optional[str] = None


class IndianPlateValidator:
    """Validates Indian license plate formats."""

    # Indian state codes (RTO codes)
    STATE_CODES = {
        "AP": "Andhra Pradesh", "AR": "Arunachal Pradesh", "AS": "Assam",
        "BR": "Bihar", "CH": "Chandigarh", "DN": "Dadra and Nagar Haveli",
        "DD": "Daman and Diu", "DL": "Delhi", "GA": "Goa", "GJ": "Gujarat",
        "HR": "Haryana", "HP": "Himachal Pradesh", "JK": "Jammu and Kashmir",
        "JH": "Jharkhand", "KN": "Karnataka", "KL": "Kerala", "MP": "Madhya Pradesh",
        "MH": "Maharashtra", "MN": "Manipur", "ML": "Meghalaya", "MZ": "Mizoram",
        "NL": "Nagaland", "OD": "Odisha", "PB": "Punjab", "RJ": "Rajasthan",
        "SK": "Sikkim", "TN": "Tamil Nadu", "TS": "Telangana", "TR": "Tripura",
        "UP": "Uttar Pradesh", "WB": "West Bengal", "CH": "Chandigarh",
        "PY": "Puducherry", "DL": "Delhi"

    }

    # Pattern: [STATE_CODE][0-9]{2}[A-Z]{1,2}[0-9]{4}
    # Or: [0-9]{2}[A-Z]{1,2}[0-9]{4} (new pattern)
    # Or: [A-Z]{2}[0-9]{1,2}[A-Z]{1,2}[0-9]{4} (old pattern)

    _OLD_PATTERN = re.compile(r'^([A-Z]{2})([0-9]{1,2})([A-Z]{1,2})([0-9]{4})$')
    _NEW_PATTERN = re.compile(r'^([A-Z]{2})([0-9]{2})([A-Z]{1,2})([0-9]{4})$')
    _STATE_ONLY_PATTERN = re.compile(r'^([A-Z]{2})([0-9]{4})$')

    @staticmethod
    def validate(plate_text: str) -> bool:
        """Validate if a string is a plausible Indian license plate."""
        if not plate_text or len(plate_text) < 6:
            return False

        plate_text = plate_text.strip().upper()

        # Check old pattern: XX##XX## (e.g., AP01AB1234)
        if IndianPlateValidator._OLD_PATTERN.match(plate_text):
            return True

        # Check new pattern: XX##YY#### (e.g., AP23AB1234)
        if IndianPlateValidator._NEW_PATTERN.match(plate_text):
            return True

        # Check state-only pattern (e.g., DL01AB1234 -> DL)
        if IndianPlateValidator._STATE_ONLY_PATTERN.match(plate_text):
            return True

        return False

    @staticmethod
    def extract_state_code(plate_text: str) -> Optional[str]:
        """Extract the state code from a validated Indian plate."""
        plate_text = plate_text.strip().upper()

        # Try new pattern first (XX##YY####)
        match = IndianPlateValidator._NEW_PATTERN.match(plate_text)
        if match:
            return match.group(1)

        # Try old pattern (XX##XX##)
        match = IndianPlateValidator._OLD_PATTERN.match(plate_text)
        if match:
            return match.group(1)

        # Try state-only
        match = IndianPlateValidator._STATE_ONLY_PATTERN.match(plate_text)
        if match:
            return match.group(1)

        return None

    @staticmethod
    def extract_district_number(plate_text: str) -> Optional[str]:
        """Extract the district/series number from a plate."""
        plate_text = plate_text.strip().upper()

        # New pattern: XX##YY#### -> YY
        match = IndianPlateValidator._NEW_PATTERN.match(plate_text)
        if match:
            return match.group(2)

        # Old pattern: XX##XX## -> XX
        match = IndianPlateValidator._OLD_PATTERN.match(plate_text)
        if match:
            return match.group(2)

        return None


class ANPRService:
    """
    Automatic Number Plate Recognition service.
    Currently supports template-based validation; OCR integration
    would plug into this interface.
    """

    def __init__(self, enabled: bool = False, region: str = "india"):
        self.enabled = enabled
        self.region = region
        self.validator = IndianPlateValidator()
        self._plate_cache: Dict[str, PlateDetection] = {}
        self._cache_max_size = 1000

    def process_frame(self, frame: np.ndarray, detections: List[Dict[str, Any]]) -> List[PlateDetection]:
        """
        Process a frame for ANPR.
        :param frame: The video frame
        :param detections: List of detection dicts with 'bbox' key
        :return: List of detected plate info
        """
        if not self.enabled:
            return []

        results = []
        for det in detections:
            bbox = det.get("bbox", [])
            if len(bbox) != 4:
                continue

            # Crop the region of interest
            x1, y1, x2, y2 = bbox
            x1, y1 = max(0, x1), max(0, y1)
            x2, y2 = min(frame.shape[1], x2), min(frame.shape[0], y2)

            if x2 <= x1 or y2 <= y1:
                continue

            roi = frame[y1:y2, x1:x2]

            # Simple template-based detection for now
            # In production, this would use PaddleOCE, Tesseract, etc.
            plate_info = self._detect_plate_template(roi)

            if plate_info:
                results.append(plate_info)

        return results

    def _detect_plate_template(self, roi: np.ndarray) -> Optional[PlateDetection]:
        """
        Template-based plate detection placeholder.
        Would be replaced by actual OCR in production.
        """
        # For now, return None - OCR integration would go here
        # This is where Tesseract/PaddleOCR would be called
        return None

    def validate_plate(self, plate_text: str) -> bool:
        """Validate a plate text string."""
        return self.validator.validate(plate_text)

    def get_state_code(self, plate_text: str) -> Optional[str]:
        """Get the state code from a plate."""
        return self.validator.extract_state_code(plate_text)

    def get_district_number(self, plate_text: str) -> Optional[str]:
        """Get the district number from a plate."""
        return self.validator.extract_district_number(plate_text)

    def mask_plate_in_frame(self, frame: np.ndarray, bboxes: List[List[float]]) -> np.ndarray:
        """
        Mask/plate-blur license plates in a frame for privacy.
        :param frame: Input BGR frame
        :param bboxes: List of [x1, y1, x2, y2] bounding boxes
        :return: Frame with plates masked
        """
        result = frame.copy()
        for bbox in bboxes:
            x1, y1, x2, y2 = map(int, bbox)
            # Apply blur to plate region
            roi = result[y1:y2, x1:x2]
            if roi.size > 0:
                result[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (99, 99), 0)
        return result

    def cache_plate(self, plate_text: str, plate_info: PlateDetection) -> None:
        """Cache a plate detection result."""
        if len(self._plate_cache) >= self._cache_max_size:
            # Remove oldest
            oldest_key = next(iter(self._plate_cache))
            del self._plate_cache[oldest_key]
        self._plate_cache[plate_text] = plate_info

    def get_cached_plate(self, plate_text: str) -> Optional[PlateDetection]:
        """Get a cached plate detection."""
        return self._plate_cache.get(plate_text.upper())