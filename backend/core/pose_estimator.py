"""
PoseEstimator - Clean minimal skeleton overlay.
Thin lines, small dots, no face landmarks.
"""

import cv2
import math
import numpy as np
from ultralytics import YOLO
from utils.logger import get_logger

logger = get_logger(__name__)

KP = {
    "nose": 0, "left_eye": 1, "right_eye": 2,
    "left_ear": 3, "right_ear": 4,
    "left_shoulder": 5, "right_shoulder": 6,
    "left_elbow": 7, "right_elbow": 8,
    "left_wrist": 9, "right_wrist": 10,
    "left_hip": 11, "right_hip": 12,
    "left_knee": 13, "right_knee": 14,
    "left_ankle": 15, "right_ankle": 16,
}

SKELETON = [
    (5, 6),   # shoulders
    (5, 7),   # left upper arm
    (7, 9),   # left lower arm
    (6, 8),   # right upper arm
    (8, 10),  # right lower arm
    (5, 11),  # left torso
    (6, 12),  # right torso
    (11, 12), # hips
    (11, 13), # left upper leg
    (13, 15), # left lower leg
    (12, 14), # right upper leg
    (14, 16), # right lower leg
]

# Keypoints to skip drawing (face landmarks)
SKIP_KPS = {0, 1, 2, 3, 4}  # nose, eyes, ears


class PoseEstimator:
    def __init__(self, model_path: str = "models/yolov8n-pose.pt"):
        logger.info(f"Loading pose model: {model_path}")
        self.model = YOLO(model_path)
        logger.info("Pose model ready ✓")

    # UPDATE THIS inside estimate() in pose_estimator.py
    def estimate(self, frame: np.ndarray) -> list:
        results = self.model(frame, verbose=False)[0]
        persons = []

        if results.keypoints is None:
            return persons

        for i, kps in enumerate(results.keypoints.data):
            keypoints = kps.tolist()
            bbox = results.boxes.xyxy[i].tolist() if results.boxes else [0, 0, 0, 0]
            
            persons.append({
                "keypoints": keypoints,
                "bbox": [int(v) for v in bbox],
                "stance_threat": self._check_fighting_stance(keypoints) # <-- ADD THIS LINE
            })

        return persons

    def get_keypoint(self, person: dict, name: str):
        idx = KP.get(name)
        if idx is None:
            return None
        kps = person["keypoints"]
        if idx >= len(kps):
            return None
        kp = kps[idx]
        return kp if kp[2] > 0.4 else None
    
    def _check_fighting_stance(self, kps: list) -> bool:
        """Mathematically checks if the person has their 'guard up'."""
        if len(kps) < 13: # Need at least up to hips
            return False
            
        # Extract Y coordinates and Confidences (OpenCV: Y=0 is top of screen)
        _, l_sho_y, l_sho_c = kps[5]  # Left Shoulder
        _, r_sho_y, r_sho_c = kps[6]  # Right Shoulder
        _, l_wri_y, l_wri_c = kps[9]  # Left Wrist
        _, r_wri_y, r_wri_c = kps[10] # Right Wrist
        _, l_hip_y, l_hip_c = kps[11] # Left Hip
        
        # If the model can't clearly see the arms, ignore it to prevent false alarms
        if l_sho_c < 0.5 or r_sho_c < 0.5 or l_wri_c < 0.5 or r_wri_c < 0.5 or l_hip_c < 0.5:
            return False
            
        avg_sho_y = (l_sho_y + r_sho_y) / 2
        torso_height = abs(l_hip_y - avg_sho_y)
        
        # FIGHTING STANCE LOGIC: 
        # Both wrists must be raised above the middle of the chest.
        # In OpenCV, lower Y value means higher up on the screen.
        chest_line = avg_sho_y + (torso_height * 0.3)
        
        guard_up = (l_wri_y < chest_line) and (r_wri_y < chest_line)
        return guard_up

    def draw(self, frame: np.ndarray, persons: list) -> np.ndarray:
        h, w = frame.shape[:2]

        for person in persons:
            kps = person["keypoints"]

            if len(kps) < 17:
                continue

            # Draw skeleton lines — thin (1px), subtle color
            for a, b in SKELETON:
                if a >= len(kps) or b >= len(kps):
                    continue
                xa, ya, ca = kps[a]
                xb, yb, cb = kps[b]
                if (ca > 0.5 and cb > 0.5 and
                    10 < xa < w-10 and 10 < ya < h-10 and
                    10 < xb < w-10 and 10 < yb < h-10):
                    cv2.line(
                        frame,
                        (int(xa), int(ya)),
                        (int(xb), int(yb)),
                        (0, 200, 200),   # cyan-ish, not too bright
                        1,               # FIX: thickness 1 — thin lines
                        cv2.LINE_AA,
                    )

            # Draw keypoints — tiny dots, skip face
            for idx, (x, y, conf) in enumerate(kps):
                if idx in SKIP_KPS:
                    continue
                if conf > 0.5 and 10 < x < w-10 and 10 < y < h-10:
                    cv2.circle(
                        frame,
                        (int(x), int(y)),
                        2,               # FIX: radius 2 — tiny dots
                        (0, 230, 230),
                        -1,
                        cv2.LINE_AA,
                    )

        return frame