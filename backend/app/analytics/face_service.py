import cv2
import numpy as np
import base64
import json
from typing import List, Optional, Dict, Any, Tuple
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class FaceDetectionResult:
    """Result of a face detection operation."""

    def __init__(
        self,
        bbox: List[float],
        confidence: float,
        landmarks: Optional[List[Tuple[float, float]]] = None,
        pose_angle: Optional[float] = None,
        quality_score: Optional[float] = None,
    ):
        self.bbox = bbox  # [x1, y1, x2, y2]
        self.confidence = confidence
        self.landmarks = landmarks  # [(x, y), ...] 5 facial landmarks
        self.pose_angle = pose_angle  # degrees from forward
        self.quality_score = quality_score  # 0-1, based on pose, size, clarity

    def to_dict(self) -> Dict[str, Any]:
        return {
            "bbox": self.bbox,
            "confidence": self.confidence,
            "landmarks": self.landmarks,
            "pose_angle": self.pose_angle,
            "quality_score": self.quality_score,
        }


class FaceQualityChecker:
    """Checks face image quality for enrollment/matching."""

    @staticmethod
    def check_brightness(gray_roi: np.ndarray, threshold: float = 50.0) -> bool:
        """Check if face region has sufficient brightness."""
        mean_brightness = float(np.mean(gray_roi))
        return mean_brightness > threshold

    @staticmethod
    def check_sharpness(gray_roi: np.ndarray, laplacian_threshold: float = 100.0) -> bool:
        """Check if face region is in focus using Laplacian variance."""
        laplacian = cv2.Laplacian(gray_roi, cv2.CV_64F).var()
        return laplacian > laplacian_threshold

    @staticmethod
    def check_size(bbox: List[float], min_width: int = 40, min_height: int = 40,
                   max_width: int = 300, max_height: int = 300) -> bool:
        """Check if face bbox is within acceptable size range."""
        x1, y1, x2, y2 = bbox
        w, h = x2 - x1, y2 - y1
        return min_width <= w <= max_width and min_height <= h <= max_height

    @staticmethod
    def check_occlusion(bbox: List[float], landmarks: Optional[List[Tuple[float, float]]],
                        occlusion_threshold: float = 0.3) -> bool:
        """Check if face is partially occluded based on landmarks."""
        if landmarks is None:
            return False  # No landmark data = can't assess

        # Simple check: if any landmark is outside bbox, consider partially occluded
        x1, y1, x2, y2 = bbox
        for lx, ly in landmarks:
            if lx < x1 or lx > x2 or ly < y1 or ly > y2:
                return True  # Occluded
        return False


class FaceService:
    """
    Face detection and recognition service.
    Operates under feature flags with quality checks and policy-controlled storage.
    """

    def __init__(self, enabled: bool = False, quality_required: bool = True):
        self.enabled = enabled
        self.quality_required = quality_required
        self._known_faces: Dict[str, np.ndarray] = {}  # face_id -> embedding
        self._face_count = 0

    def detect_faces(self, frame: np.ndarray) -> List[FaceDetectionResult]:
        """
        Detect faces in a frame.
        :param frame: BGR image frame
        :return: List of FaceDetectionResult
        """
        if not self.enabled:
            return []

        results: List[FaceDetectionResult] = []

        try:
            # Convert to grayscale for detection
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

            # Use Haar Cascade as fallback; in production would use MTCNN, RetinaFace, etc.
            face_cascade = cv2.CascadeClassifier(
                cv2.data.haarcascades + 'haarcascade_frontalface_default.xml'
            )

            faces = face_cascade.detectMultiScale(
                gray, scaleFactor=1.1, minNeighbors=5, minSize=(30, 30)
            )

            for (x, y, w, h) in faces:
                bbox = [float(x), float(y), float(x + w), float(y + h)]

                # Extract ROI for quality assessment
                gray_roi = gray[y:y + h, x:x + w]
                rgb_roi = frame[y:y + h, x:x + w]

                # Quality checks
                confidence = 0.85  # Haar cascade confidence estimate
                quality_score = 1.0

                if self.quality_required:
                    # Check brightness
                    brightness_ok = FaceQualityChecker.check_brightness(gray_roi)
                    # Check sharpness
                    sharpness_ok = FaceQualityChecker.check_sharpness(gray_roi)
                    # Check size
                    size_ok = FaceQualityChecker.check_size(bbox)
                    # Check occlusion
                    occlusion_ok = FaceQualityChecker.check_occlusion(bbox, None)

                    # Combined quality score
                    quality_metrics = [brightness_ok, sharpness_ok, size_ok]
                    quality_score = float(np.mean([int(m) for m in quality_metrics]))

                    if not all(quality_metrics):
                        confidence *= quality_score  # Reduce confidence

                # Estimate pose angle (simple heuristic)
                pose_angle = abs(w - h) * 0.1  # placeholder

                result = FaceDetectionResult(
                    bbox=bbox,
                    confidence=confidence,
                    landmarks=None,  # Would be detected by more advanced models
                    pose_angle=pose_angle,
                    quality_score=min(quality_score, 1.0),
                )
                results.append(result)

        except Exception as e:
            logger.error(f"Face detection error: {e}", exc_info=True)

        return results

    def detect_faces_advanced(self, frame: np.ndarray) -> List[FaceDetectionResult]:
        """
        Advanced face detection using dlib or MTCNN placeholder.
        Currently delegates to basic detector.
        """
        return self.detect_faces(frame)

    def register_known_face(self, face_id: str, embedding: np.ndarray) -> bool:
        """Register a known face with embedding vector."""
        if face_id and len(embedding.shape) == 1:
            self._known_faces[face_id] = embedding
            logger.info(f"Registered known face: {face_id}")
            return True
        return False

    def recognize_face(self, embedding: np.ndarray, threshold: float = 0.6) -> Optional[str]:
        """
        Recognize a face embedding against known faces.
        :param embedding: 128-dimensional face embedding
        :param threshold: Distance threshold for matching
        :return: Face ID if matched, None otherwise
        """
        if not self._known_faces:
            return None

        best_match_id = None
        best_distance = float("inf")

        for face_id, known_embedding in self._known_faces.items():
            # Euclidean distance
            distance = float(np.linalg.norm(embedding - known_embedding))
            if distance < best_distance and distance < threshold:
                best_distance = distance
                best_match_id = face_id

        return best_match_id

    def blur_faces_in_frame(self, frame: np.ndarray, results: List[FaceDetectionResult]) -> np.ndarray:
        """
        Blur all detected faces in a frame for privacy.
        :param frame: Input BGR frame
        :param results: FaceDetectionResult list
        :return: Frame with faces blurred
        """
        result = frame.copy()
        for res in results:
            x1, y1, x2, y2 = map(int, res.bbox)
            if x2 > x1 and y2 > y1:
                roi = result[y1:y2, x1:x2]
                if roi.size > 0:
                    result[y1:y2, x1:x2] = cv2.GaussianBlur(roi, (99, 99), 0)
        return result

    def anonymize_frame(self, frame: np.ndarray, results: List[FaceDetectionResult]) -> np.ndarray:
        """Alias for blur_faces_in_frame - privacy-preserving operation."""
        return self.blur_faces_in_frame(frame, results)