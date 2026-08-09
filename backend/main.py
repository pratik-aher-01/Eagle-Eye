"""
Eagle Eye - AI Public Safety System
Main FastAPI server — Full system with Telegram alerts
"""

import asyncio
import base64
import cv2
import json
import time
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from pathlib import Path

from config import CONFIG
from core.detector import ViolenceDetector
from core.pose_estimator import PoseEstimator
from core.tension_scorer import TensionScorer
from core.alert_manager import AlertManager
from core.violence_classifier import ViolenceClassifier
from core.abandoned_object_detector import AbandonedObjectDetector
from core.face_capture import FaceCapture
from core.telegram_alerter import TelegramAlerter
from utils.camera import CameraStream
from utils.logger import get_logger

logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("🦅 Eagle Eye starting up...")
    app.state.detector            = ViolenceDetector()
    app.state.pose_estimator      = PoseEstimator()
    app.state.tension_scorer      = TensionScorer()
    app.state.alert_manager       = AlertManager()
    app.state.violence_classifier = ViolenceClassifier()
    app.state.abandoned_detector  = AbandonedObjectDetector(abandon_threshold=5.0)
    app.state.face_capture        = FaceCapture()
    app.state.telegram            = TelegramAlerter()
    app.state.connected_clients   = []
    app.state.latest_payload      = None

    # Send startup notification
    await app.state.telegram.send_system_online()
    yield
    logger.info("Eagle Eye shutting down.")


app = FastAPI(title="Eagle Eye API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


async def broadcast(clients: list, message: dict):
    dead = []
    for ws in clients:
        try:
            await ws.send_text(json.dumps(message))
        except Exception:
            dead.append(ws)
    for ws in dead:
        clients.remove(ws)


async def analysis_loop(app):
    cam = CameraStream(CONFIG["camera_url"])
    logger.info(f"Camera stream: {CONFIG['camera_url']}")

    frame_count          = 0
    fps_start            = time.time()
    cached_detections    = []
    cached_poses         = []
    cached_tension       = 0.0
    cached_alert         = None
    cached_violence      = 0.0
    cached_abandoned     = []
    cached_capture       = None
    cached_stance_person = None

    FRAME_SKIP   = CONFIG.get("frame_skip", 3)
    CLIP_SKIP    = 15
    JPEG_QUALITY = 60

    while True:
        frame = cam.read()
        if frame is None:
            await asyncio.sleep(0.01)
            continue

        frame_count += 1
        frame = cv2.resize(frame, (640, 480))

        if frame_count % FRAME_SKIP == 0:
            try:
                cached_detections = app.state.detector.detect(frame)
                cached_poses      = app.state.pose_estimator.estimate(frame)

                if frame_count % CLIP_SKIP == 0:
                    cached_violence = app.state.violence_classifier.classify(frame)

                cached_tension = app.state.tension_scorer.score(
                    cached_poses, cached_detections,
                    frame_count, frame, cached_violence,
                )

                # Stance threat detection
                cached_stance_person = next((p for p in cached_poses if p.get("stance_threat")), None)
                if cached_stance_person:
                    capture = app.state.face_capture.capture_stance(frame, cached_stance_person["bbox"])
                    if capture:
                        cached_capture = capture
                        asyncio.create_task(
                            app.state.telegram.send_stance_alert(
                                tension=cached_tension,
                                capture=capture
                            )
                        )

                # Abandoned object detection
                cached_abandoned = app.state.abandoned_detector.update(
                    frame,
                    cached_detections,
                    cached_poses,
                    app.state.face_capture
                )

                # Face capture on weapon detection
                has_weapon = any(
                    d.get("threat") in ("primary", "secondary")
                    for d in cached_detections
                )

                if has_weapon:
                    capture = app.state.face_capture.capture(
                        frame, cached_detections, cached_poses
                    )
                    if capture:
                        cached_capture = capture
                        weapon_det = next(
                            (d for d in cached_detections if d.get("threat") in ("primary", "secondary")),
                            None
                        )
                        if weapon_det:
                            asyncio.create_task(
                                app.state.telegram.send_weapon_alert(
                                    weapon_label = weapon_det["label"],
                                    tension      = cached_tension,
                                    capture      = capture,
                                    persons      = len([d for d in cached_detections if d.get("threat") == "person"]),
                                )
                            )

                # Abandoned object alerts
                for ab in cached_abandoned:
                    if ab.get("urgency") in ("HIGH", "MEDIUM"):
                        asyncio.create_task(
                            app.state.telegram.send_abandoned_alert(
                                label    = ab["label"],
                                duration = ab["stationary_time"],
                                urgency  = ab["urgency"],
                                face_b64 = ab.get("owner_face")
                            )
                        )

                # FIX: Evaluate alert FIRST, then send tension alert
                cached_alert = app.state.alert_manager.evaluate(
                    cached_tension, cached_detections
                )

                # Now safe to use cached_alert — it's never None here
                level = cached_alert.get("level") if cached_alert else "SAFE"
                if level in ("ALERT", "CRITICAL"):
                    asyncio.create_task(
                        app.state.telegram.send_tension_alert(
                            tension = cached_tension,
                            level   = level,
                        )
                    )

            except Exception as e:
                logger.warning(f"Inference error: {e}")

        # Draw annotations
        annotated = frame.copy()
        annotated = app.state.detector.draw(annotated, cached_detections)
        annotated = app.state.pose_estimator.draw(annotated, cached_poses)
        annotated = app.state.abandoned_detector.draw(annotated, cached_detections)

        _, buffer = cv2.imencode(
            ".jpg", annotated, [cv2.IMWRITE_JPEG_QUALITY, JPEG_QUALITY]
        )
        frame_b64 = base64.b64encode(buffer).decode("utf-8")

        elapsed = time.time() - fps_start
        fps     = frame_count / elapsed if elapsed > 0 else 0

        payload = {
            "type":            "frame",
            "frame":           frame_b64,
            "tension":         round(cached_tension, 3),
            "fps":             round(fps, 1),
            "detections":      cached_detections,
            "alert":           cached_alert,
            "violence":        round(cached_violence, 3),
            "abandoned":       cached_abandoned,
            "capture":         cached_capture,
            "stance_detected": bool(cached_stance_person),
            "timestamp":       time.time(),
        }

        app.state.latest_payload = payload
        await broadcast(app.state.connected_clients, payload)
        await asyncio.sleep(1 / CONFIG["target_fps"])


@app.get("/health")
def health():
    return {"status": "ok", "system": "Eagle Eye"}


@app.get("/snapshots")
def get_snapshots():
    snaps = list(Path("snapshots").glob("*.jpg"))
    return {"count": len(snaps), "files": [s.name for s in snaps[-10:]]}


@app.get("/config")
def get_config():
    return {k: v for k, v in CONFIG.items() if k != "camera_url"}


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    app.state.connected_clients.append(websocket)
    logger.info(f"Client connected. Total: {len(app.state.connected_clients)}")

    # Start analysis loop only on first client connection
    if len(app.state.connected_clients) == 1:
        asyncio.create_task(analysis_loop(app))

    # Send last known frame immediately so client isn't blank
    if app.state.latest_payload:
        await websocket.send_text(json.dumps(app.state.latest_payload))

    try:
        while True:
            data = await websocket.receive_text()
            msg  = json.loads(data)
            if msg.get("type") == "set_sensitivity":
                app.state.tension_scorer.set_sensitivity(msg["value"])
    except WebSocketDisconnect:
        if websocket in app.state.connected_clients:
            app.state.connected_clients.remove(websocket)
        logger.info(f"Client disconnected. Total: {len(app.state.connected_clients)}")


if __name__ == "__main__":
    import uvicorn
    # FIX: Port changed from 3000 → 8000 (3000 is reserved for React frontend)
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=False)