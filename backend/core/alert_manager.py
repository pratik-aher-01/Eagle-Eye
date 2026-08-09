"""
AlertManager - decides when to fire alerts based on tension score.
Implements cooldown to avoid alert spam.
"""

import time
from utils.logger import get_logger

logger = get_logger(__name__)

ALERT_LEVELS = {
    "SAFE":     {"min": 0.00, "color": "#00ff88", "emoji": "✅"},
    "WATCH":    {"min": 0.30, "color": "#ffdd00", "emoji": "👁️"},
    "WARNING":  {"min": 0.50, "color": "#ff8800", "emoji": "⚠️"},
    "ALERT":    {"min": 0.70, "color": "#ff2200", "emoji": "🚨"},
    "CRITICAL": {"min": 0.90, "color": "#ff0000", "emoji": "🔴"},
}


class AlertManager:
    def __init__(self, cooldown: float = 10.0):
        self.cooldown = cooldown
        self._last_alert_time = 0
        self._alert_count = 0
        self._history = []  # [(timestamp, level, tension)]

    def evaluate(self, tension: float, detections: list[dict]) -> dict | None:
        """
        Returns alert dict if threshold crossed and cooldown passed.
        Returns None otherwise.
        """
        level = self._get_level(tension)

        alert = {
            "level": level,
            "tension": tension,
            "color": ALERT_LEVELS[level]["color"],
            "emoji": ALERT_LEVELS[level]["emoji"],
            "timestamp": time.time(),
            "detections_count": len(detections),
        }

        now = time.time()
        if level in ("ALERT", "CRITICAL", "WARNING"):
            if now - self._last_alert_time > self.cooldown:
                self._last_alert_time = now
                self._alert_count += 1
                self._history.append((now, level, tension))
                logger.warning(f"🚨 ALERT [{level}] tension={tension:.2f}")
                alert["triggered"] = True
                return alert

        alert["triggered"] = False
        return alert

    def _get_level(self, tension: float) -> str:
        level = "SAFE"
        for name, cfg in ALERT_LEVELS.items():
            if tension >= cfg["min"]:
                level = name
        return level

    def get_stats(self) -> dict:
        return {
            "total_alerts": self._alert_count,
            "history": self._history[-20:],  # Last 20
        }
