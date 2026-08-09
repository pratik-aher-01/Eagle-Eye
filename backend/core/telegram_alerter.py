"""
Eagle Eye — Telegram Alert System
Sends real-time alerts to police Telegram when:
1. Weapon detected → sends message + suspect photo + face crop
2. Abandoned object detected → sends message + location
3. Critical tension → sends warning message

Uses Telegram Bot API — no SDK needed, just HTTP requests.
"""

import cv2
import time
import asyncio
import aiohttp
import numpy as np
from pathlib import Path
from utils.logger import get_logger

logger = get_logger(__name__)

# ─────────────────────────────────────────────
# CONFIGURATION
# ─────────────────────────────────────────────
BOT_TOKEN   = "8655565637:AAGDnCErMSYk8OXK2u4B1AjYhO-_QRLSF-0"
CHAT_ID     = "-5287354537"
LOCATION    = "Main Entrance — Sector A"   # Change per camera
SYSTEM_NAME = "Eagle Eye AI Safety System"

BASE_URL = f"https://api.telegram.org/bot{BOT_TOKEN}"


class TelegramAlerter:
    def __init__(self):
        self._last_weapon_alert   = 0
        self._last_abandon_alert  = 0
        self._last_tension_alert  = 0
        self._weapon_cooldown     = 30    # seconds between weapon alerts
        self._abandon_cooldown    = 20    # seconds between abandon alerts
        self._tension_cooldown    = 60    # seconds between tension alerts
        self._alert_count         = 0
        logger.info("Telegram alerter ready ✓")

    async def send_weapon_alert(self, weapon_label: str, tension: float,
                                 capture: dict, persons: int):
        """Send weapon detection alert with suspect photo."""
        now = time.time()
        if now - self._last_weapon_alert < self._weapon_cooldown:
            return
        self._last_weapon_alert = now
        self._alert_count      += 1

        threat_emoji = "🔴" if weapon_label.lower() in ["gun", "pistol", "rifle", "knife", "sword"] else "🟠"

        message = f"""🚨 *EAGLE EYE ALERT #{self._alert_count}*
━━━━━━━━━━━━━━━━━━━━
{threat_emoji} *WEAPON DETECTED: {weapon_label.upper()}*

📍 *Location:* {LOCATION}
⏰ *Time:* {time.strftime('%H:%M:%S | %d %b %Y')}
📊 *Tension Score:* {round(tension * 100)}%
👤 *Persons in frame:* {persons}

⚡ *Immediate response required.*
_— {SYSTEM_NAME}_"""

        # Send text message
        await self._send_message(message)

        # Send suspect photo if available
        if capture and capture.get("person_crop"):
            caption = f"🎯 SUSPECT IDENTIFIED\nWeapon: {weapon_label.upper()} | Time: {capture.get('timestamp_str', '')}"
            await self._send_photo_b64(capture["person_crop"], caption)

        # Send face crop if available
        if capture and capture.get("face_crop"):
            caption = f"👤 FACIAL CAPTURE — Alert #{self._alert_count}"
            await self._send_photo_b64(capture["face_crop"], caption)

        logger.info(f"📱 Telegram weapon alert sent — {weapon_label}")

    async def send_abandoned_alert(self, label: str, duration: float, urgency: str, face_b64: str = None):
        """Send abandoned object alert with suspected owner photo."""
        now = time.time()
        if now - self._last_abandon_alert < self._abandon_cooldown:
            return
        self._last_abandon_alert = now
        self._alert_count       += 1

        urgency_emoji = "🔴" if urgency == "HIGH" else "🟡"

        message = f"""⚠️ *EAGLE EYE ALERT #{self._alert_count}*
━━━━━━━━━━━━━━━━━━━━
{urgency_emoji} *UNATTENDED OBJECT DETECTED*

🎒 *Object:* {label.upper()}
📍 *Location:* {LOCATION}
⏰ *Time:* {time.strftime('%H:%M:%S | %d %b %Y')}
⏱ *Stationary for:* {round(duration)} seconds
🚨 *Priority:* {urgency}

⚡ *Possible threat — verify immediately.*
_Inspired by Taj Hotel attack protocol_
_— {SYSTEM_NAME}_"""

        await self._send_message(message)
        # NEW: Send the photo if we caught their face!
        if face_b64:
            caption = f"👤 *SUSPECTED OWNER* — Left {label.upper()} at {LOCATION}"
            await self._send_photo_b64(face_b64, caption)

        logger.info(f"📱 Telegram abandoned object alert sent")

    async def send_tension_alert(self, tension: float, level: str):
        """Send high tension warning."""
        now = time.time()
        if now - self._last_tension_alert < self._tension_cooldown:
            return
        if tension < 0.75:  # Only send for ALERT/CRITICAL
            return
        self._last_tension_alert = now
        self._alert_count       += 1

        message = f"""⚠️ *EAGLE EYE WARNING #{self._alert_count}*
━━━━━━━━━━━━━━━━━━━━
🔴 *HIGH TENSION DETECTED*

📍 *Location:* {LOCATION}
⏰ *Time:* {time.strftime('%H:%M:%S | %d %b %Y')}
📊 *Tension Score:* {round(tension * 100)}% — *{level}*

🚨 *Situation escalating — monitor closely.*
_— {SYSTEM_NAME}_"""

        await self._send_message(message)
        logger.info(f"📱 Telegram tension alert sent — {level}")

    async def send_system_online(self):
        """Send startup notification."""
        message = f"""✅ *EAGLE EYE ONLINE*
━━━━━━━━━━━━━━━━━━━━
🦅 System initialized successfully

📍 *Camera:* {LOCATION}
⏰ *Started:* {time.strftime('%H:%M:%S | %d %b %Y')}
🤖 *AI Brains:* YOLO + CLIP + Optical Flow
🔫 *Weapon Detection:* Active
🎒 *Abandoned Object:* Active (5s threshold)
📸 *Face Capture:* Active

_Monitoring started — {SYSTEM_NAME}_"""

        await self._send_message(message)
        logger.info("📱 Telegram startup notification sent")

    async def send_stance_alert(self, tension: float, capture: dict):
        """Send pre-violence fighting stance alert."""
        now = time.time()
        # Reuse tension cooldown to prevent spamming
        if now - self._last_tension_alert < self._tension_cooldown:
            return
            
        self._last_tension_alert = now
        self._alert_count       += 1

        message = f"""⚠️ *EAGLE EYE ALERT #{self._alert_count}*
━━━━━━━━━━━━━━━━━━━━
🥊 *PRE-VIOLENCE: AGGRESSIVE STANCE DETECTED*

📍 *Location:* {LOCATION}
⏰ *Time:* {time.strftime('%H:%M:%S | %d %b %Y')}
📊 *Tension Score:* {round(tension * 100)}%

⚡ *Physical altercation likely. Monitor immediately.*
_— {SYSTEM_NAME}_"""

        await self._send_message(message)

        # Send the tightest crop we have (face preferred, full person fallback)
        if capture and capture.get("face_crop"):
            await self._send_photo_b64(capture["face_crop"], f"👤 SUSPECT FACIAL ID — Alert #{self._alert_count}")
        elif capture and capture.get("person_crop"):
            await self._send_photo_b64(capture["person_crop"], f"👤 SUSPECT IDENTIFIED — Alert #{self._alert_count}")

        logger.info(f"📱 Telegram fighting stance alert sent")    

    async def _send_message(self, text: str):
        """Send text message via Telegram."""
        try:
            url  = f"{BASE_URL}/sendMessage"
            data = {
                "chat_id":    CHAT_ID,
                "text":       text,
                "parse_mode": "Markdown",
            }
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                    if resp.status != 200:
                        logger.warning(f"Telegram message failed: {resp.status}")
        except Exception as e:
            logger.warning(f"Telegram send error: {e}")

    async def _send_photo_b64(self, photo_b64: str, caption: str):
        """Send photo from base64 string."""
        try:
            import base64
            import io

            # Decode base64 to bytes
            img_bytes = base64.b64decode(photo_b64)
            url = f"{BASE_URL}/sendPhoto"

            data = aiohttp.FormData()
            data.add_field("chat_id", CHAT_ID)
            data.add_field("caption", caption)
            data.add_field("parse_mode", "Markdown")
            data.add_field("photo", io.BytesIO(img_bytes),
                          filename="capture.jpg",
                          content_type="image/jpeg")

            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=data, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        body = await resp.text()
                        logger.warning(f"Telegram photo failed: {resp.status} — {body[:100]}")
        except Exception as e:
            logger.warning(f"Telegram photo error: {e}")

    async def _send_photo_file(self, image_path: str, caption: str):
        """Send photo from file path."""
        try:
            url = f"{BASE_URL}/sendPhoto"
            data = aiohttp.FormData()
            data.add_field("chat_id", CHAT_ID)
            data.add_field("caption", caption)

            with open(image_path, "rb") as f:
                data.add_field("photo", f, filename="snapshot.jpg", content_type="image/jpeg")

            async with aiohttp.ClientSession() as session:
                async with session.post(url, data=data, timeout=aiohttp.ClientTimeout(total=15)) as resp:
                    if resp.status != 200:
                        logger.warning(f"Telegram photo file failed: {resp.status}")
        except Exception as e:
            logger.warning(f"Telegram photo file error: {e}")