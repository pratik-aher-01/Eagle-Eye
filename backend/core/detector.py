"""
ViolenceDetector - Clean thin bounding boxes, no confidence numbers.
"""

import cv2
import numpy as np
from pathlib import Path
from ultralytics import YOLO
from utils.logger import get_logger

logger = get_logger(__name__)

PRIMARY_WEAPONS   = ["gun", "pistol", "rifle", "knife", "sword", "firearm", "shotgun", "handgun"]
SECONDARY_WEAPONS = ["bat", "baseball bat", "stick", "hockey stick", "scissors"]


class ViolenceDetector:
    def __init__(
        self,
        person_model_path: str = "models/yolo11n.pt",
        weapon_model_path: str = "models/weapon_yolo.pt",
    ):
        logger.info(f"Loading person model: {person_model_path}")
        self.person_model   = YOLO(person_model_path)
        self.conf_threshold = 0.65   # raised slightly to reduce false positives

        self.weapon_model = None
        if Path(weapon_model_path).exists():
            logger.info(f"Loading weapon model: {weapon_model_path}")
            self.weapon_model = YOLO(weapon_model_path)
            logger.info("Weapon model ready ✓")
        else:
            logger.info("No weapon model — using base COCO classes only")

        logger.info("Detector ready ✓")

    def detect(self, frame: np.ndarray) -> list:
        detections = []

        # 1. Ask YOLO for EVERYTHING (drop the global conf to 0.30)
        results = self.person_model(frame, conf=0.30, verbose=False)[0]

        IGNORE_CLASSES = ["bottle", "cup", "bowl", "chair", "tv",
                  "laptop", "book", "clock", "vase", "cell phone",
                  "remote", "keyboard", "mouse", "potted plant",
                  "refrigerator", "microwave", "oven", "sink",
                  "bed", "couch", "dining table", "toilet"]

        for box in results.boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
            conf  = float(box.conf[0])
            label = self.person_model.names[int(box.cls[0])].lower()

            # Skip irrelevant COCO classes
            if label in IGNORE_CLASSES:
                continue

            # 2. SPLIT CONFIDENCE LOGIC
            if label == "person":
                # Use your strict threshold for people (0.65)
                if conf < self.conf_threshold: 
                    continue
            else:
                # Use a forgiving threshold for bags, suitcases, etc. (0.35)
                if conf < 0.35: 
                    continue

            detections.append({
                "label":  label,
                "conf":   round(conf, 3),
                "bbox":   [x1, y1, x2, y2],
                "threat": self._classify_threat(label),
            })
        

        # UPDATE THIS IN detector.py
        
        # Weapon model (if trained)
        if self.weapon_model is not None:
            # Step 1: Raise the base confidence slightly to filter out total garbage
            w_results = self.weapon_model(frame, conf=0.50, verbose=False)[0]
            
            for box in w_results.boxes:
                x1, y1, x2, y2 = map(int, box.xyxy[0].tolist())
                conf  = float(box.conf[0])
                label = self.weapon_model.names[int(box.cls[0])].lower()

                # ---------------------------------------------------------
                # 🛠️ THE KNIFE DAMPENER
                # Knives cause massive false positives (pens, phones, fingers).
                # Force the model to be extremely confident before accepting a knife.
                # ---------------------------------------------------------
                if "knife" in label and conf < 0.75:
                    continue  # Ignore fake knives!
                    
                # You can do the same for scissors or sticks if they glitch
                if "scissors" in label and conf < 0.65:
                    continue

                detections.append({
                    "label":  label,
                    "conf":   round(conf, 3),
                    "bbox":   [x1, y1, x2, y2],
                    "threat": self._classify_threat(label),
                })

            return detections

    def _classify_threat(self, label: str) -> str:
        if any(w in label for w in PRIMARY_WEAPONS):
            return "primary"
        if any(w in label for w in SECONDARY_WEAPONS):
            return "secondary"
        if label == "person":
            return "person"
        return "other"

    def draw(self, frame: np.ndarray, detections: list) -> np.ndarray:
        for det in detections:
            x1, y1, x2, y2 = det["bbox"]
            threat = det.get("threat", "other")
            label  = det["label"]

            # Color per threat level
            if threat == "primary":
                color        = (0, 0, 220)
                display      = label.upper()
            elif threat == "secondary":
                color        = (0, 120, 255)
                display      = label.upper()
            elif threat == "person":
                color        = (0, 210, 90)
                display      = "PERSON"
            else:
                continue   # skip drawing non-person, non-weapon detections

            # FIX: thin box line — thickness 1 instead of 2
            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 1)

            # Small clean label — no confidence number
            font       = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.42
            thickness  = 1
            (tw, th), _ = cv2.getTextSize(display, font, font_scale, thickness)

            # Label background
            cv2.rectangle(
                frame,
                (x1, y1 - th - 6),
                (x1 + tw + 6, y1),
                color, -1,
            )
            # Label text
            cv2.putText(
                frame, display,
                (x1 + 3, y1 - 3),
                font, font_scale,
                (0, 0, 0), thickness, cv2.LINE_AA,
            )

        return frame

    def set_confidence(self, threshold: float):
        self.conf_threshold = max(0.1, min(0.95, threshold))