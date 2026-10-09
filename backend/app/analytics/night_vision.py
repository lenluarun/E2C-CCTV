import cv2
import numpy as np
from typing import Optional, Tuple


class NightVisionProcessor:
    """
    Night vision / low-light enhancement processing pipeline.
    Supports multiple enhancement modes for IR, thermal, and visible-light low-light scenarios.
    """

    def __init__(self, mode: str = "adaptive"):
        self.mode = mode
        self._last_luminance = 0.0

    def estimate_luminance(self, frame: np.ndarray) -> float:
        """Estimate average luminance of a frame (0-255 grayscale equivalent)."""
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        else:
            gray = frame
        self._last_luminance = float(np.mean(gray))
        return self._last_luminance

    def enhance(self, frame: np.ndarray, luminance: Optional[float] = None) -> np.ndarray:
        """
        Apply night vision enhancement to a frame.
        :param frame: Input BGR or grayscale frame
        :param luminance: Pre-computed luminance (0-255). If None, estimates from frame.
        :return: Enhanced frame
        """
        if luminance is None:
            luminance = self.estimate_luminance(frame)

        # Determine enhancement based on luminance range
        if luminance < 30:
            return self._extreme_low_light(frame)
        elif luminance < 80:
            return self._very_low_light(frame)
        elif luminance < 150:
            return self._low_light(frame)
        else:
            return frame  # No enhancement needed

    def _extreme_low_light(self, frame: np.ndarray) -> np.ndarray:
        """Enhance for extreme low light (luminance < 30)."""
        # Convert to LAB color space
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)

        # Apply CLAHE to L channel
        clahe = cv2.createClipLimit(3.0)
        enhanced_l = clahe.apply(l_channel)

        # Merge and convert back
        enhanced_lab = cv2.merge([enhanced_l, a_channel, b_channel])
        result = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

        # Add mild gamma correction
        gamma = 0.7
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in range(256)]).astype("uint8")
        result = cv2.LUT(result, table)

        return result

    def _very_low_light(self, frame: np.ndarray) -> np.ndarray:
        """Enhance for very low light (30 <= luminance < 80)."""
        # Convert to grayscale for luminance estimation
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        # Apply CLAHE with moderate clip limit
        clahe = cv2.createClipLimit(2.0)
        gray_enhanced = clahe.apply(gray)

        # Apply slight Gaussian blur to reduce noise
        gray_enhanced = cv2.GaussianBlur(gray_enhanced, (3, 3), 0)

        # Convert back to BGR
        result = cv2.cvtColor(gray_enhanced, cv2.COLOR_GRAY2BGR)

        # Slight gamma correction
        gamma = 0.8
        inv_gamma = 1.0 / gamma
        table = np.array([((i / 255.0) ** inv_gamma) * 255 for i in range(256)]).astype("uint8")
        result = cv2.LUT(result, table)

        return result

    def _low_light(self, frame: np.ndarray) -> np.ndarray:
        """Enhance for moderate low light (80 <= luminance < 150)."""
        # Apply CLAHE with light clip limit
        lab = cv2.cvtColor(frame, cv2.COLOR_BGR2LAB)
        l_channel, a_channel, b_channel = cv2.split(lab)

        clahe = cv2.createClipLimit(1.5)
        enhanced_l = clahe.apply(l_channel)

        enhanced_lab = cv2.merge([enhanced_l, a_channel, b_channel])
        result = cv2.cvtColor(enhanced_lab, cv2.COLOR_LAB2BGR)

        return result

    def adaptive_threshold(self, frame: np.ndarray, method: str = "otsu") -> np.ndarray:
        """
        Apply adaptive thresholding for binary segmentation in low light.
        :param frame: Input frame (BGR or grayscale)
        :param method: "otsu" or "adaptive_gaussian"
        :return: Binary thresholded frame
        """
        gray = frame
        if len(frame.shape) == 3:
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        if method == "otsu":
            _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        else:
            binary = cv2.adaptiveThreshold(
                gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY, 11, 2
            )

        return binary

    def denoise(self, frame: np.ndarray, method: str = "bilateral") -> np.ndarray:
        """
        Denoise a low-light frame.
        :param frame: Input frame
        :param method: "bilateral" or "gaussian"
        :return: Denoised frame
        """
        if method == "bilateral":
            return cv2.bilateralFilter(frame, 9, 75, 75)
        elif method == "gaussian":
            return cv2.GaussianBlur(frame, (5, 5), 0)
        return frame