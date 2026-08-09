"""
Eagle Eye Configuration — Phase 1
"""

CONFIG = {
    "camera_url": "http://10.228.231.203:8080/video",  # <-- YOUR PHONE IP

    "yolo_model":   "models/yolo11n.pt",
    "pose_model":   "models/yolov8n-pose.pt",
    "weapon_model": "models/weapon_yolo.pt",   # loads only if exists

    # Detection thresholds
    "violence_conf_threshold": 0.50,
    "tension_alert_threshold": 0.65,
    "tension_warn_threshold":  0.40,

    # Performance — tuned for RTX 3050 + WiFi
    "target_fps":  30,   # display FPS
    "frame_skip":  4,   
    "input_size":  320,

    "alert_cooldown":  15,
    "tension_window":  15,   # shorter = faster reaction
}