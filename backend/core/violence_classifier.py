"""
ViolenceClassifier - Brain 3
Uses CLIP zero-shot classification to detect violent scenes.
Runs every 10th frame to avoid slowing down the system.
"""

import cv2
import numpy as np
import torch
from PIL import Image
from transformers import CLIPProcessor, CLIPModel
from utils.logger import get_logger

logger = get_logger(__name__)

VIOLENT_LABELS = [
    "people fighting",
    "physical assault",
    "mob attacking person",
    "person being attacked",
    "violent struggle",
]

NORMAL_LABELS = [
    "people walking normally",
    "peaceful crowd",
    "normal daily activity",
]

ALL_LABELS = VIOLENT_LABELS + NORMAL_LABELS


class ViolenceClassifier:
    def __init__(self):
        logger.info("Loading CLIP violence classifier...")
        self.device    = "cuda" if torch.cuda.is_available() else "cpu"
        self.model     = CLIPModel.from_pretrained("openai/clip-vit-base-patch32")
        self.processor = CLIPProcessor.from_pretrained("openai/clip-vit-base-patch32")
        self.model.to(self.device)
        self.model.eval()
        logger.info(f"CLIP loaded on {self.device} ✓")

    def classify(self, frame: np.ndarray) -> float:
        """
        Returns violence score 0.0 - 1.0.
        0.0 = peaceful, 1.0 = violent scene.
        """
        try:
            img    = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            inputs = self.processor(
                text=ALL_LABELS,
                images=img,
                return_tensors="pt",
                padding=True,
            ).to(self.device)

            with torch.no_grad():
                outputs = self.model(**inputs)
                probs   = outputs.logits_per_image.softmax(dim=1)[0]

            # Sum probabilities of all violent labels
            violence_score = float(probs[:len(VIOLENT_LABELS)].sum())
            logger.debug(f"CLIP violence score: {violence_score:.3f}")
            return round(min(1.0, violence_score), 3)

        except Exception as e:
            logger.warning(f"CLIP classify error: {e}")
            return 0.0