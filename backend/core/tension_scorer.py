"""
TensionScorer - Eagle Eye Phase 3
Triple signal system:
  1. Optical flow    — sudden movement, chaos, acceleration
  2. Weapon detector — knife/gun hard floor
  3. CLIP classifier — violence scene understanding
"""

import cv2
import math
import time
import numpy as np
from collections import deque
from utils.logger import get_logger


logger = get_logger(__name__)


class TensionScorer:
    def __init__(self, window_size: int = 8):
        self.window       = deque(maxlen=window_size)
        self.sensitivity  = 1.0
        self._prev_gray   = None
        self._prev_mag    = None
        self._person_count = 1
        self._last_stance_time = 0.0

        self._flow_params = dict(
            pyr_scale  = 0.5,
            levels     = 2,
            winsize    = 15,
            iterations = 2,
            poly_n     = 5,
            poly_sigma = 1.2,
            flags      = 0,
        )

    def score(self, persons: list, detections: list, frame_idx: int,
              frame=None, violence_score: float = 0.0) -> float:
        """
        violence_score: from CLIP classifier (0.0-1.0), default 0.0
        """
        try:
            raw = self._compute_raw(persons, detections, frame, violence_score)
        except Exception as e:
            logger.warning(f"TensionScorer error: {e}")
            return float(np.mean(self.window)) if self.window else 0.0

        adjusted = min(1.0, raw * self.sensitivity)
        self.window.append(adjusted)

        if not self.window:
            return 0.0

        weights  = np.linspace(0.2, 1.0, len(self.window))
        smoothed = float(np.average(list(self.window), weights=weights))
        return round(min(1.0, smoothed), 3)

    # UPDATE THIS in tension_scorer.py
    def _compute_raw(self, persons, detections, frame, violence_score) -> float:
        weapon_score = self._weapon_score(detections)
        flow_score   = self._optical_flow_score(frame, len(persons))
        crowd_score  = self._crowd_score(persons)

        now = time.time()
        stance_detected_this_frame = False
        
        for p in persons:
            if p.get("stance_threat"):
                stance_detected_this_frame = True
                self._last_stance_time = now  # Reset the clock!
                break

        # If we saw a stance in the last 2 seconds, keep the score high
        stance_score = 0.0
        if stance_detected_this_frame or (now - self._last_stance_time < 2.0):
            stance_score = 0.65 

        # Proximity Fix 
        num_people = len(persons)
        if num_people == 0:
            flow_score = 0.0
        elif num_people <= 2:
            flow_score *= 0.25 
        elif num_people <= 4:
            flow_score *= 0.60 

        # Quadruple signal — take the strongest
        base = max(
            weapon_score,                                          
            violence_score * 0.85, 
            stance_score,             
            (flow_score * 0.75) + (crowd_score * 0.10),           
        )

        # Compounding Boosts
        if weapon_score > 0 and flow_score > 0.4:
            base += 0.15 
        if violence_score > 0.5 and flow_score > 0.4:
            base += 0.10 
        if stance_score > 0 and flow_score > 0.4:
            base += 0.15

        return min(1.0, base)

    def _optical_flow_score(self, frame, person_count: int = 1) -> float:
        if frame is None:
            return 0.0

        small = cv2.resize(frame, (320, 240))
        gray  = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        gray  = cv2.GaussianBlur(gray, (7, 7), 1.5)

        if self._prev_gray is None:
            self._prev_gray = gray
            return 0.0

        flow = cv2.calcOpticalFlowFarneback(
            self._prev_gray, gray, None, **self._flow_params
        )
        self._prev_gray = gray

        fx, fy    = flow[..., 0], flow[..., 1]
        magnitude = np.sqrt(fx**2 + fy**2)

        significant_mask  = magnitude > 2.0
        significant_ratio = float(np.sum(significant_mask)) / magnitude.size

        if significant_ratio < 0.25:
            self._prev_mag = magnitude.copy()
            return 0.0

        avg_mag = float(np.mean(magnitude[significant_mask]))

        # Normalize by crowd size
        n_persons      = max(1, person_count)
        normalized_mag = avg_mag / (n_persons ** 0.4)
        speed_score    = min(1.0, max(0.0, (normalized_mag - 6.0) / 12.0))

        # Acceleration score
        accel_score = 0.0
        if self._prev_mag is not None:
            accel       = float(np.mean(np.abs(magnitude - self._prev_mag)))
            accel_score = min(1.0, max(0.0, (accel - 1.2) / 3.0))
        self._prev_mag = magnitude.copy()

        # Directional chaos
        chaos_score  = 0.0
        moving_mask  = magnitude > 3.0
        moving_pixels = int(np.sum(moving_mask))
        if moving_pixels > 100:
            angles    = np.arctan2(fy[moving_mask], fx[moving_mask])
            sin_mean  = float(np.mean(np.sin(angles)))
            cos_mean  = float(np.mean(np.cos(angles)))
            resultant = math.sqrt(sin_mean**2 + cos_mean**2)
            chaos_score = (1.0 - resultant) * min(1.0, speed_score * 2)

        return min(1.0, (accel_score * 0.55) + (speed_score * 0.25) + (chaos_score * 0.20))

    def _weapon_score(self, detections: list) -> float:
        PRIMARY   = ["gun", "pistol", "rifle", "knife", "sword",
                     "firearm", "shotgun", "handgun", "bicak", "weapon"]
        SECONDARY = ["bat", "scissors", "baseball bat",
                     "hockey stick", "stick", "stump", "baton"]

        score = 0.0
        for det in detections:
            label = det["label"].lower()
            if any(w in label for w in PRIMARY):
                score = max(score, 0.80)
            elif any(w in label for w in SECONDARY):
                score = max(score, 0.50)
        return score

    def _crowd_score(self, persons: list) -> float:
        n = len(persons)
        if n <= 4:
            return 0.0
        return min(1.0, (n - 4) / 8.0)

    def set_sensitivity(self, value: float):
        self.sensitivity = max(0.5, min(2.0, value))
        logger.info(f"Sensitivity set to {self.sensitivity}")