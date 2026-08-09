"""
FaceCapture - Eagle Eye
When a weapon is detected:
1. Captures full frame screenshot
2. Finds the person closest to the weapon
3. Zooms into their face region
4. Saves snapshot with timestamp to snapshots/ folder
5. Returns base64 encoded face crop for dashboard display
"""

import cv2
import os
import time
import base64
import numpy as np
from pathlib import Path
from utils.logger import get_logger

logger = get_logger(__name__)

SNAPSHOTS_DIR = Path("snapshots")
SNAPSHOTS_DIR.mkdir(exist_ok=True)


class FaceCapture:
    def __init__(self):
        # OpenCV face detector — works offline, no extra model needed
        cascade_path = cv2.data.haarcascades + "haarcascade_frontalface_default.xml"
        self.face_cascade = cv2.CascadeClassifier(cascade_path)
        self._last_capture_time = 0
        self._capture_cooldown  = 5.0   # seconds between captures
        self._capture_count     = 0
        logger.info("Face capture system ready ✓")

    def capture(self, frame: np.ndarray, detections: list, persons: list) -> dict | None:
        """
        Called when weapon detected.
        Returns dict with snapshot info or None if cooldown active.
        """
        now = time.time()
        if now - self._last_capture_time < self._capture_cooldown:
            return None

        # Find weapon detection
        weapon_det = None
        for det in detections:
            if det.get("threat") in ("primary", "secondary"):
                weapon_det = det
                break

        if not weapon_det:
            return None

        self._last_capture_time = now
        self._capture_count    += 1

        weapon_bbox = weapon_det["bbox"]
        weapon_cx   = (weapon_bbox[0] + weapon_bbox[2]) / 2
        weapon_cy   = (weapon_bbox[1] + weapon_bbox[3]) / 2

        # Find closest person to weapon
        closest_person = None
        min_dist       = float("inf")
        for det in detections:
            if det.get("threat") == "person":
                bbox = det["bbox"]
                px   = (bbox[0] + bbox[2]) / 2
                py   = (bbox[1] + bbox[3]) / 2
                dist = ((px - weapon_cx)**2 + (py - weapon_cy)**2) ** 0.5
                if dist < min_dist:
                    min_dist       = dist
                    closest_person = det

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        result    = {
            "timestamp":     now,
            "timestamp_str": time.strftime("%H:%M:%S"),
            "weapon":        weapon_det["label"],
            "capture_id":    self._capture_count,
            "full_frame":    None,
            "person_crop":   None,
            "face_crop":     None,
        }

        # 1. Save full frame with annotations
        full_annotated = frame.copy()
        # Draw red box around weapon
        x1, y1, x2, y2 = weapon_bbox
        cv2.rectangle(full_annotated, (x1, y1), (x2, y2), (0, 0, 255), 3)
        cv2.putText(full_annotated, f"WEAPON: {weapon_det['label'].upper()}",
                    (x1, y1-10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,0,255), 2)

        # Add timestamp overlay
        cv2.putText(full_annotated,
                    f"EAGLE EYE CAPTURE | {time.strftime('%Y-%m-%d %H:%M:%S')}",
                    (10, frame.shape[0]-10),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255,255,255), 1)

        full_path = SNAPSHOTS_DIR / f"capture_{timestamp}_full.jpg"
        cv2.imwrite(str(full_path), full_annotated)
        result["full_frame"] = self._to_base64(full_annotated)
        logger.info(f"Full frame saved: {full_path}")

        # 2. Crop person region (zoom on weapon holder)
        if closest_person:
            px1, py1, px2, py2 = closest_person["bbox"]
            # Expand crop by 20% for context
            h, w = frame.shape[:2]
            pad_x = int((px2-px1) * 0.2)
            pad_y = int((py2-py1) * 0.2)
            px1   = max(0, px1 - pad_x)
            py1   = max(0, py1 - pad_y)
            px2   = min(w, px2 + pad_x)
            py2   = min(h, py2 + pad_y)

            person_crop = frame[py1:py2, px1:px2].copy()
            if person_crop.size > 0:
                # Upscale for clarity
                person_crop = cv2.resize(person_crop, None, fx=2, fy=2,
                                         interpolation=cv2.INTER_LANCZOS4)
                person_path = SNAPSHOTS_DIR / f"capture_{timestamp}_person.jpg"
                cv2.imwrite(str(person_path), person_crop)
                result["person_crop"] = self._to_base64(person_crop)
                logger.info(f"Person crop saved: {person_path}")

                # 3. Detect face in person crop
                face_b64 = self._detect_face(person_crop, timestamp)
                result["face_crop"] = face_b64

        return result

    def _detect_face(self, person_crop: np.ndarray, timestamp: str) -> str | None:
        """Detect and crop face from person image."""
        try:
            gray   = cv2.cvtColor(person_crop, cv2.COLOR_BGR2GRAY)
            gray   = cv2.equalizeHist(gray)  # improve contrast
            faces  = self.face_cascade.detectMultiScale(
                gray,
                scaleFactor = 1.1,
                minNeighbors = 4,
                minSize      = (40, 40),
            )

            if len(faces) == 0:
                logger.info("No face detected in person crop")
                return None

            # Take largest face
            x, y, fw, fh = max(faces, key=lambda f: f[2]*f[3])

            # Add padding around face
            pad   = int(fw * 0.3)
            h, w  = person_crop.shape[:2]
            fx1   = max(0, x - pad)
            fy1   = max(0, y - pad)
            fx2   = min(w, x + fw + pad)
            fy2   = min(h, y + fh + pad)

            face_crop = person_crop[fy1:fy2, fx1:fx2].copy()
            if face_crop.size == 0:
                return None

            # Upscale face for clarity
            face_crop = cv2.resize(face_crop, (200, 200), interpolation=cv2.INTER_LANCZOS4)

            # Draw green box on original person crop
            cv2.rectangle(person_crop, (fx1, fy1), (fx2, fy2), (0, 255, 0), 2)
            cv2.putText(person_crop, "FACE DETECTED", (fx1, fy1-5),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0,255,0), 1)

            face_path = SNAPSHOTS_DIR / f"capture_{timestamp}_face.jpg"
            cv2.imwrite(str(face_path), face_crop)
            logger.info(f"Face crop saved: {face_path}")

            return self._to_base64(face_crop)

        except Exception as e:
            logger.warning(f"Face detection error: {e}")
            return None
        
    def capture_owner(self, frame: np.ndarray, obj_bbox: list, detections: list) -> str | None:
        """Finds the closest person to a newly detected object and captures their face."""
        obj_cx = (obj_bbox[0] + obj_bbox[2]) / 2
        obj_cy = (obj_bbox[1] + obj_bbox[3]) / 2

        closest_person = None
        min_dist = float("inf")

        for det in detections:
            if det.get("threat") == "person" or det.get("label") == "person":
                px1, py1, px2, py2 = det["bbox"]
                px = (px1 + px2) / 2
                py = (py1 + py2) / 2
                dist = ((px - obj_cx)**2 + (py - obj_cy)**2) ** 0.5
                if dist < min_dist:
                    min_dist = dist
                    closest_person = det

        # If the person is too far away when the bag is first seen, abort
        if not closest_person or min_dist > 300: 
            return None

        timestamp = time.strftime("%Y%m%d_%H%M%S")
        px1, py1, px2, py2 = closest_person["bbox"]

        # Crop person with padding
        h, w = frame.shape[:2]
        pad_x = int((px2 - px1) * 0.2)
        pad_y = int((py2 - py1) * 0.2)
        px1 = max(0, px1 - pad_x)
        py1 = max(0, py1 - pad_y)
        px2 = min(w, px2 + pad_x)
        py2 = min(h, py2 + pad_y)

        person_crop = frame[py1:py2, px1:px2].copy()
        if person_crop.size == 0:
            return None

        # Upscale
        person_crop = cv2.resize(person_crop, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)

        # Try to detect the face. If no face is found, fallback to the full person crop!
        face_b64 = self._detect_face(person_crop, timestamp)
        if face_b64:
            return face_b64
            
        return self._to_base64(person_crop)
    
    def capture_stance(self, frame: np.ndarray, person_bbox: list) -> dict | None:
        """Captures the face of a person exhibiting a fighting stance."""
        now = time.time()
        # Share the same cooldown as the weapon capture so we don't spam
        if now - self._last_capture_time < self._capture_cooldown:
            return None

        self._last_capture_time = now
        self._capture_count    += 1
        timestamp = time.strftime("%Y%m%d_%H%M%S")

        px1, py1, px2, py2 = person_bbox

        # Add 20% padding to get the full head and shoulders
        h, w = frame.shape[:2]
        pad_x = int((px2 - px1) * 0.2)
        pad_y = int((py2 - py1) * 0.2)
        px1 = max(0, px1 - pad_x)
        py1 = max(0, py1 - pad_y)
        px2 = min(w, px2 + pad_x)
        py2 = min(h, py2 + pad_y)

        person_crop = frame[py1:py2, px1:px2].copy()
        if person_crop.size == 0:
            return None

        # Upscale for better face detection
        person_crop = cv2.resize(person_crop, None, fx=2, fy=2, interpolation=cv2.INTER_LANCZOS4)
        face_b64 = self._detect_face(person_crop, timestamp)

        return {
            "timestamp":     now,
            "timestamp_str": time.strftime("%H:%M:%S"),
            "weapon":        "AGGRESSIVE STANCE", # Label it for the frontend dashboard
            "capture_id":    self._capture_count,
            "person_crop":   self._to_base64(person_crop),
            "face_crop":     face_b64,
        }

    def _to_base64(self, img: np.ndarray) -> str:
        _, buffer = cv2.imencode(".jpg", img, [cv2.IMWRITE_JPEG_QUALITY, 85])
        return base64.b64encode(buffer).decode("utf-8")

    def get_snapshot_count(self) -> int:
        return self._capture_count