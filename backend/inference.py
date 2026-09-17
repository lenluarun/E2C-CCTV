"""
LocateAnything-3B Inference Engine for IBVAP
Uses the official transformers AutoModel API for high-quality visual grounding.
"""
import logging
import os
import re
import sys
import time
from pathlib import Path
from typing import List, Dict, Any, Optional
from PIL import Image
import numpy as np
import torch

logger = logging.getLogger(__name__)

# Add LocateAnything to path
DEFAULT_MODEL_PATHS = [
    os.path.join(os.path.dirname(__file__), "..", "models", "LocateAnything-3B"),
    r"C:\\Users\\arune\\.cache\\huggingface\\hub\\models--nvidia--LocateAnything-3B",
    r"C:\\Users\\arune\\Documents\\github_f\\SIH\\models\\LocateAnything-3B"
]

def get_valid_model_path():
    for path in DEFAULT_MODEL_PATHS:
        abs_path = os.path.abspath(path)
        if os.path.isdir(abs_path):
            return abs_path
    return None

LOCATE_ANYTHING_PATH = get_valid_model_path()
if LOCATE_ANYTHING_PATH:
    sys.path.append(LOCATE_ANYTHING_PATH)
else:
    logger.warning("No valid LocateAnything-3B model directory found in default paths.")


class LocateAnythingEngine:
    """Production inference engine using LocateAnything-3B with official transformers API."""

    def __init__(
        self,
        model_path: str = None,
        device: str = "cuda",
        dtype=torch.bfloat16,
        max_new_tokens: int = 8192,
        temperature: float = 0.7,
        top_p: float = 0.9,
        repetition_penalty: float = 1.1
    ):
        """
        Initialize the LocateAnything-3B model from local storage.

        Args:
            model_path: Path to the LocateAnything-3B model (default: local download)
            device: Device to run inference on (cuda/cpu)
            dtype: Torch dtype for inference (bfloat16/float16/float32)
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature
            top_p: Nucleus sampling parameter
            repetition_penalty: Repetition penalty for generation
        """
        logger.info("Initializing LocateAnything-3B Engine...")
        self.is_loaded = False
        self.device = device if torch.cuda.is_available() else "cpu"
        self.dtype = dtype if self.device == "cuda" else torch.float32
        self.model_path = model_path or LOCATE_ANYTHING_PATH
        self.max_new_tokens = max_new_tokens
        self.temperature = temperature
        self.top_p = top_p
        self.repetition_penalty = repetition_penalty
        self._inference_error_reported = False

        # Force offline mode for local model
        os.environ["HF_HUB_OFFLINE"] = "1"
        os.environ["TRANSFORMERS_OFFLINE"] = "1"

        try:
            logger.info(f"Loading model from {self.model_path}...")
            from transformers import AutoModel, AutoTokenizer, AutoProcessor

            # Load tokenizer and processor first
            self.tokenizer = AutoTokenizer.from_pretrained(
                self.model_path,
                trust_remote_code=True
            )
            self.processor = AutoProcessor.from_pretrained(
                self.model_path,
                trust_remote_code=True
            )
            token_limit = int(os.getenv("LA_INPUT_TOKEN_LIMIT", "1024"))
            if hasattr(self.processor, "image_processor"):
                self.processor.image_processor.in_token_limit = token_limit

            # Load model
            model_load_kwargs = {
                "dtype": self.dtype,
                "trust_remote_code": True,
                "attn_implementation": "sdpa",
                "low_cpu_mem_usage": True,
                "offload_state_dict": True,
            }
            if self.device == "cuda":
                model_load_kwargs["device_map"] = {"": "cuda:0"}
                model_load_kwargs["offload_folder"] = str(Path(self.model_path) / ".model_offload")

            self.model = AutoModel.from_pretrained(
                self.model_path,
                **model_load_kwargs
            ).eval()

            self.is_loaded = True
            logger.info("LocateAnything-3B model loaded successfully!")

        except Exception as e:
            logger.error("Failed to load LocateAnything model: %s", e)
            logger.error("LocateAnything model initialization failed; inference is disabled")
            self.is_loaded = False

    def process_frame(
        self,
        frame: np.ndarray,
        prompt: str = "person",
        generation_mode: str = "hybrid",
        max_new_tokens: int = None,
        temperature: float = None
    ) -> List[List]:
        """
        Run inference using LocateAnything official API.

        Args:
            frame: OpenCV BGR frame (numpy array)
            prompt: Natural language query for detection/grounding
            generation_mode: "fast" (MTP), "slow" (AR), "hybrid" (default)
            max_new_tokens: Maximum tokens to generate
            temperature: Sampling temperature

        Returns:
            List of detections: [[x_min, y_min, x_max, y_max, label, confidence], ...]
        """
        if not prompt:
            prompt = "person"

        h, w = frame.shape[:2]
        detections = []

        if self.is_loaded:
            try:
                # Convert OpenCV BGR to RGB PIL Image
                frame_rgb = frame[:, :, ::-1]
                pil_img = Image.fromarray(frame_rgb)

                # Build full prompt with the standard template
                full_prompt = f"Locate all the instances that matches the following description: {prompt}."

                # Prepare messages in chat format
                messages = [
                    {
                        "role": "user",
                        "content": [
                            {"type": "image", "image": pil_img},
                            {"type": "text", "text": full_prompt}
                        ]
                    }
                ]

                # Apply chat template
                text = self.processor.apply_chat_template(
                    messages,
                    tokenize=False,
                    add_generation_prompt=True
                )

                # Process vision info
                images, videos = self.processor.process_vision_info(messages)
                inputs = self.processor(
                    text=[text],
                    images=images,
                    videos=videos,
                    return_tensors="pt"
                ).to(self.device)

                # Move pixel_values to correct dtype
                if "pixel_values" in inputs:
                    inputs["pixel_values"] = inputs["pixel_values"].to(self.dtype)

                # Generate
                gen_kwargs = {
                    "max_new_tokens": max_new_tokens or self.max_new_tokens,
                    "use_cache": True,
                    "generation_mode": generation_mode,
                    "temperature": temperature or self.temperature,
                    "top_p": self.top_p,
                    "repetition_penalty": self.repetition_penalty,
                    "do_sample": True,
                }

                with torch.no_grad():
                    response = self.model.generate(
                        **inputs,
                        tokenizer=self.tokenizer,
                        **gen_kwargs
                    )

                # Extract generated text. The custom model returns a string unless verbose mode is enabled.
                if isinstance(response, tuple):
                    response = response[0]

                if isinstance(response, str):
                    raw_response = response
                else:
                    generated_ids = response
                    input_len = inputs["input_ids"].shape[1]
                    new_tokens = generated_ids[0][input_len:]
                    if hasattr(new_tokens, "detach"):
                        new_tokens = new_tokens.detach().to("cpu").tolist()
                    raw_response = self.tokenizer.decode(new_tokens, skip_special_tokens=True)

                logger.debug(f"Model Raw Output: {raw_response[:500]}...")

                # Parse model output for bounding boxes
                boxes = self._parse_boxes(raw_response, w, h)

                for box in boxes:
                    x_min, y_min, x_max, y_max = box
                    if x_max > x_min and y_max > y_min:
                        label = self._extract_label_from_prompt(prompt)
                        detections.append([x_min, y_min, x_max, y_max, label, 0.95])

            except torch.cuda.OutOfMemoryError as e:
                self.is_loaded = False
                if torch.cuda.is_available():
                    torch.cuda.empty_cache()
                if not self._inference_error_reported:
                    logger.error("Inference disabled after CUDA out-of-memory error: %s", e)
                    self._inference_error_reported = True
            except Exception as e:
                if not self._inference_error_reported:
                    logger.error(f"Inference error: {e}", exc_info=True)
                    self._inference_error_reported = True

        return detections

    def _parse_boxes(self, text: str, img_width: int, img_height: int) -> List[List[int]]:
        """
        Parse model output into pixel-coordinate bounding boxes.

        LocateAnything format: <box><x1><y1><x2><y2></box> where coords are in [0, 1000]
        Also handles point format: <box><x><y></box>
        """
        boxes = []

        # Pattern for box coordinates: <box><num><num><num><num></box>
        box_pattern = r"<box><(\d+)><(\d+)><(\d+)><(\d+)></box>"

        for match in re.finditer(box_pattern, text):
            x1, y1, x2, y2 = [int(g) for g in match.groups()]

            # Convert from 0-1000 normalized coordinates to pixel coordinates
            px1 = int((x1 / 1000.0) * img_width)
            py1 = int((y1 / 1000.0) * img_height)
            px2 = int((x2 / 1000.0) * img_width)
            py2 = int((y2 / 1000.0) * img_height)

            # Ensure coordinates are within bounds
            px1 = max(0, min(px1, img_width - 1))
            py1 = max(0, min(py1, img_height - 1))
            px2 = max(0, min(px2, img_width - 1))
            py2 = max(0, min(py2, img_height - 1))

            # Ensure x1 < x2 and y1 < y2
            x_min, x_max = sorted([px1, px2])
            y_min, y_max = sorted([py1, py2])

            if x_max > x_min and y_max > y_min:
                boxes.append([x_min, y_min, x_max, y_max])

        return boxes

    def _extract_label_from_prompt(self, prompt: str) -> str:
        """Extract a readable label from the prompt."""
        prefix = "Locate all the instances that matches the following description: "
        if prompt.startswith(prefix):
            prompt = prompt[len(prefix):]
        if prompt.endswith("."):
            prompt = prompt[:-1]

        # Split by </c> separator and take first category
        categories = prompt.split("</c>")
        return categories[0].strip().title() if categories else "Object"

    def detect_objects(self, frame: np.ndarray, categories: List[str], **kwargs) -> List[List]:
        """Object detection with multiple categories."""
        cats = "</c>".join(categories)
        prompt = f"Locate all the instances that matches the following description: {cats}."
        return self.process_frame(frame, prompt, **kwargs)

    def ground_phrase(self, frame: np.ndarray, phrase: str, multi: bool = True, **kwargs) -> List[List]:
        """Phrase grounding - locate objects matching a description."""
        if multi:
            prompt = f"Locate all the instances that match the following description: {phrase}."
        else:
            prompt = f"Locate a single instance that matches the following description: {phrase}."
        return self.process_frame(frame, prompt, **kwargs)

    def detect_text(self, frame: np.ndarray, **kwargs) -> List[List]:
        """Scene text detection."""
        prompt = "Detect all the text in box format."
        return self.process_frame(frame, prompt, **kwargs)

    def ground_text(self, frame: np.ndarray, phrase: str, **kwargs) -> List[List]:
        """Text grounding - locate specific text."""
        prompt = f"Please locate the text referred as {phrase}."
        return self.process_frame(frame, prompt, **kwargs)

    def point_to(self, frame: np.ndarray, phrase: str, **kwargs) -> List[List]:
        """Pointing - locate and point to an object."""
        prompt = f"Point to: {phrase}."
        return self.process_frame(frame, prompt, **kwargs)


class MockEngine:
    """Mock engine that simulates detections for demonstration purposes."""

    def __init__(self):
        self.is_loaded = True
        self.frame_count = 0
        import random
        # Create some random moving objects
        self.objects = [
            {"x": random.randint(100, 400), "y": random.randint(100, 300), "dx": random.choice([-2, 2]), "dy": random.choice([-1, 1]), "label": "person"},
            {"x": random.randint(300, 600), "y": random.randint(200, 400), "dx": random.choice([-3, 3]), "dy": random.choice([-2, 2]), "label": "car"},
        ]

    def process_frame(self, frame, prompt="person", **kwargs):
        """Simulate bounding boxes moving across the screen."""
        self.frame_count += 1
        h, w = frame.shape[:2]
        
        detections = []
        import random
        import time
        
        # Determine labels to show based on prompt
        allowed_labels = []
        prompt_lower = prompt.lower()
        if "person" in prompt_lower or "human" in prompt_lower:
            allowed_labels.append("person")
        if any(v in prompt_lower for v in ["car", "truck", "bus", "motorcycle", "bicycle", "vehicle"]):
            allowed_labels.append("car")
            
        if not allowed_labels:
            allowed_labels = ["person", "car"] # fallback

        # Update and return objects
        for obj in self.objects:
            # Move object
            obj["x"] += obj["dx"]
            obj["y"] += obj["dy"]
            
            # Bounce off walls
            if obj["x"] < 50 or obj["x"] > w - 100:
                obj["dx"] *= -1
            if obj["y"] < 50 or obj["y"] > h - 100:
                obj["dy"] *= -1
                
            if obj["label"] in allowed_labels:
                # Add some jitter to confidence
                conf = 0.85 + random.random() * 0.1
                
                # width and height based on label
                if obj["label"] == "person":
                    bw, bh = 50, 120
                else:
                    bw, bh = 150, 80
                    
                x_min = max(0, obj["x"] - bw//2)
                y_min = max(0, obj["y"] - bh//2)
                x_max = min(w, obj["x"] + bw//2)
                y_max = min(h, obj["y"] + bh//2)
                
                detections.append([x_min, y_min, x_max, y_max, obj["label"], conf])
                
        # Randomly add a "threat" occasionally if requested
        if any(kw in prompt_lower for kw in ["weapon", "suspicious", "bag"]):
            if self.frame_count % 150 > 100: # Show for 50 frames, then hide for 100
                detections.append([w//2 - 20, h//2 - 20, w//2 + 20, h//2 + 20, "suspicious bag", 0.92])

        # simulate processing time
        time.sleep(0.05)
        return detections

    def detect_objects(self, frame, categories: list, **kwargs):
        cats = "</c>".join(categories)
        prompt = f"Locate all the instances that matches the following description: {cats}."
        return self.process_frame(frame, prompt, **kwargs)

    def ground_phrase(self, frame, phrase: str, multi: bool = True, **kwargs):
        if multi:
            prompt = f"Locate all the instances that match the following description: {phrase}."
        else:
            prompt = f"Locate a single instance that matches the following description: {phrase}."
        return self.process_frame(frame, prompt, **kwargs)

    def detect_text(self, frame, **kwargs):
        prompt = "Detect all the text in box format."
        return self.process_frame(frame, prompt, **kwargs)

    def ground_text(self, frame, phrase: str, **kwargs):
        prompt = f"Please locate the text referred as {phrase}."
        return self.process_frame(frame, prompt, **kwargs)

    def point_to(self, frame, phrase: str, **kwargs):
        prompt = f"Point to: {phrase}."
        return self.process_frame(frame, prompt, **kwargs)


def create_engine():
    """Factory function to create the appropriate engine."""
    if not torch.cuda.is_available() and os.getenv("IBVAP_ALLOW_CPU_MODEL", "0") != "1":
        logger.warning("CUDA is unavailable; real inference is disabled. Using MockEngine.")
        return MockEngine()

    try:
        engine = LocateAnythingEngine()
        if engine.is_loaded:
            return engine
    except Exception as e:
        logger.warning(f"Failed to create LocateAnythingEngine: {e}")

    logger.warning("LocateAnything model is unavailable; using MockEngine")
    return MockEngine()