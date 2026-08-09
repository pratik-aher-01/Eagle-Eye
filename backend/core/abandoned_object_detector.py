"""
AbandonedObjectDetector - Eagle Eye
Detects unattended objects left in frame for 15+ seconds.

How it works:
1. YOLO detects bags, backpacks, suitcases (Brain 1 COCO classes)
2. We track each object's position across frames
3. If object hasn't moved for 15 seconds → ABANDONED OBJECT alert
4. If person walks away leaving object → higher priority alert

Inspired by: 2008 Mumbai Taj Hotel attack — unattended bags = IED threat
"""

import time
import math
import cv2
import numpy as np
from utils.logger import get_logger

logger = get_logger(__name__)

# COCO classes we track as potentially abandoned
TRACKABLE_OBJECTS = [
    "backpack", "suitcase", "handbag",
    "bag", "luggage", "briefcase",
]

# How long object must be stationary before alert (seconds)
ABANDON_THRESHOLD = 5.0

# How many pixels movement = "object moved" (accounts for camera shake)
MOVEMENT_TOLERANCE = 30


class AbandonedObjectDetector:
    def __init__(self, abandon_threshold: float = ABANDON_THRESHOLD):
        self.abandon_threshold = abandon_threshold
        self._tracked_objects  = {}   # id → {bbox, first_seen, last_moved, center, alerted}
        self._next_id          = 0
        logger.info(f"Abandoned object detector ready (threshold: {abandon_threshold}s) ✓")

    def update(self, frame: np.ndarray, detections: list, persons: list, face_capture=None) -> list:
        now = time.time()
        """
        Call every frame with current detections.
        Returns list of abandoned object alerts.
        """
        now = time.time()

        # Extract only trackable objects from detections
        current_objects = []
        for det in detections:
            label = det["label"].lower()
            if any(t in label for t in TRACKABLE_OBJECTS):
                bbox = det["bbox"]
                cx   = (bbox[0] + bbox[2]) / 2
                cy   = (bbox[1] + bbox[3]) / 2
                current_objects.append({
                    "bbox":   bbox,
                    "center": (cx, cy),
                    "label":  det["label"],
                    "conf":   det["conf"],
                })

        # Match current objects to tracked objects
        matched_ids = set()
        for obj in current_objects:
            best_id   = None
            best_dist = float("inf")

            for tid, tracked in self._tracked_objects.items():
                dist = math.dist(obj["center"], tracked["center"])
                if dist < best_dist and dist < 150:  # 150px = same object
                    best_dist = dist
                    best_id   = tid

            if best_id is not None:
                matched_ids.add(best_id)
                tracked = self._tracked_objects[best_id]
                
                # Keep the object alive in memory to prevent flickering resets
                tracked["last_seen"] = now

                # Check if object moved significantly
                if best_dist > MOVEMENT_TOLERANCE:
                    tracked["last_moved"] = now
                    tracked["center"]     = obj["center"]
                    tracked["bbox"]       = obj["bbox"]
            else:
                # NEW FEATURE: Capture the owner's face when object is first seen!
                owner_face = None
                if face_capture:
                    owner_face = face_capture.capture_owner(frame, obj["bbox"], detections)

                # New object — start tracking
                self._tracked_objects[self._next_id] = {
                    "bbox":       obj["bbox"],
                    "center":     obj["center"],
                    "label":      obj["label"],
                    "conf":       obj["conf"],
                    "first_seen": now,
                    "last_moved": now,
                    "alerted":    False,
                    "owner_face": owner_face,  # <-- CACHED HERE
                }
                self._next_id += 1

        # Remove objects no longer in frame with a 2-second patience buffer
        PATIENCE_SECONDS = 2.0  
        gone_ids = []
        for tid, tracked in self._tracked_objects.items():
            if tid not in matched_ids:
                if now - tracked.get("last_seen", now) > PATIENCE_SECONDS:
                    gone_ids.append(tid)

        for tid in gone_ids:
            del self._tracked_objects[tid]

        # Check for abandoned objects
        alerts = []
        person_centers = []
        for p in persons:
            bbox = p["bbox"]
            person_centers.append(((bbox[0]+bbox[2])/2, (bbox[1]+bbox[3])/2))

        for tid, tracked in self._tracked_objects.items():
            stationary_time = now - tracked["last_moved"]

            if stationary_time >= self.abandon_threshold:
                # Check if any person is near the object
                obj_center = tracked["center"]
                near_person = False
                # UPDATE THIS IN abandoned_object_detector.py
                for pc in person_centers:
                    if math.dist(obj_center, pc) < 60:  # Changed from 120 to 60
                        near_person = True
                        break

                # More urgent if no person nearby (truly abandoned)
                urgency = "HIGH" if not near_person else "MEDIUM"

                # DOWN WHERE YOU APPEND THE ALERT:
                if not tracked["alerted"] or stationary_time % 30 < 2:
                    tracked["alerted"] = True
                    alerts.append({
                        "type":            "abandoned_object",
                        "label":           tracked["label"],
                        "bbox":            tracked["bbox"],
                        "stationary_time": round(stationary_time, 1),
                        "urgency":         urgency,
                        "near_person":     near_person,
                        "timestamp":       now,
                        "owner_face":      tracked.get("owner_face"), # <-- PASS IT OUT
                        "message":         f"Unattended {tracked['label']} detected for {round(stationary_time)}s",
                    })
                    logger.warning(
                        f"🎒 ABANDONED OBJECT: {tracked['label']} "
                        f"stationary for {stationary_time:.1f}s — {urgency}"
                    )

        return alerts

    def draw(self, frame: np.ndarray, detections: list) -> np.ndarray:
        """Draw tracking boxes on abandoned objects."""
        now = time.time()

        for tid, tracked in self._tracked_objects.items():
            stationary_time = now - tracked["last_moved"]
            x1, y1, x2, y2 = tracked["bbox"]

            if stationary_time >= self.abandon_threshold:
                # Red pulsing box for abandoned
                color   = (0, 0, 255)
                label   = f"⚠ ABANDONED {tracked['label'].upper()}"
                thick   = 2
            elif stationary_time >= self.abandon_threshold * 0.5:
                # Orange warning — getting close
                color   = (0, 140, 255)
                label   = f"WATCH: {tracked['label'].upper()} {round(stationary_time)}s"
                thick   = 1
            else:
                # Yellow — just tracking
                color   = (0, 220, 220)
                label   = f"{tracked['label'].upper()} {round(stationary_time)}s"
                thick   = 1

            cv2.rectangle(frame, (x1, y1), (x2, y2), color, thick)

            # Timer bar at bottom of box
            box_width   = x2 - x1
            fill_ratio  = min(1.0, stationary_time / self.abandon_threshold)
            fill_width  = int(box_width * fill_ratio)

            cv2.rectangle(frame, (x1, y2), (x2, y2+4), (50,50,50), -1)
            cv2.rectangle(frame, (x1, y2), (x1+fill_width, y2+4), color, -1)

            # Label
            font       = cv2.FONT_HERSHEY_SIMPLEX
            font_scale = 0.42
            (tw, th), _ = cv2.getTextSize(label, font, font_scale, 1)
            cv2.rectangle(frame, (x1, y1-th-6), (x1+tw+6, y1), color, -1)
            cv2.putText(frame, label, (x1+3, y1-3), font, font_scale, (0,0,0), 1, cv2.LINE_AA)

        return frame

    def get_stats(self) -> dict:
        return {
            "tracked_count": len(self._tracked_objects),
            "objects": [
                {
                    "label":          t["label"],
                    "stationary_time": round(time.time() - t["last_moved"], 1),
                }
                for t in self._tracked_objects.values()
            ]
        }