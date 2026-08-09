"""
CameraStream - handles IP Webcam (phone) or local webcam input.
Runs in a background thread so frame reads never block the main loop.
"""

import cv2
import threading
import time
from utils.logger import get_logger

logger = get_logger(__name__)


class CameraStream:
    def __init__(self, source):
        """
        source: URL string for IP Webcam (e.g. "http://192.168.1.5:8080/video")
                OR integer (0, 1) for local webcam
        """
        self.source = source
        self._frame = None
        self._running = False
        self._lock = threading.Lock()
        self._connect()

    def _connect(self):
        logger.info(f"Connecting to camera: {self.source}")
        self.cap = cv2.VideoCapture(self.source)
        if not self.cap.isOpened():
            logger.error("⚠️  Could not open camera. Check IP or cable.")
        else:
            logger.info("Camera connected ✓")

        self._running = True
        self._thread = threading.Thread(target=self._capture_loop, daemon=True)
        self._thread.start()

    def _capture_loop(self):
        while self._running:
            ret, frame = self.cap.read()
            if ret:
                with self._lock:
                    self._frame = frame
            else:
                logger.warning("Frame read failed. Reconnecting...")
                time.sleep(2)
                self.cap = cv2.VideoCapture(self.source)

    def read(self):
        """Return the latest frame (or None if not ready)."""
        with self._lock:
            return self._frame.copy() if self._frame is not None else None

    def release(self):
        self._running = False
        self.cap.release()
        logger.info("Camera released.")
