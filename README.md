# 🦅 Eagle Eye — AI Public Safety System

Real-time violence & **pre-violence tension detection** using:
- **YOLO11n** — person/violence detection
- **YOLOv8n-pose** — skeleton keypoint extraction
- **TensionScorer** — custom algorithm predicting tension ~30s before violence

Built for the AI & DS Dept Hackathon, SPPU. Hardware: i5 12th Gen + RTX 3050.

---

## Folder Structure

```
eagle-eye/
├── backend/
│   ├── main.py              # FastAPI server + WebSocket
│   ├── config.py            # All settings (change camera URL here)
│   ├── requirements.txt
│   ├── core/
│   │   ├── detector.py      # YOLO11n violence detection
│   │   ├── pose_estimator.py# YOLOv8n-pose skeleton
│   │   ├── tension_scorer.py# Pre-violence tension algorithm ⭐
│   │   └── alert_manager.py # Alert levels + cooldown
│   ├── utils/
│   │   ├── camera.py        # IP Webcam / local cam stream
│   │   └── logger.py
│   └── models/              # Drop .pt files here
├── frontend/
│   ├── src/
│   │   ├── components/      # Dashboard, LiveFeed, TensionMeter, AlertPanel
│   │   ├── hooks/           # useWebSocket, useAlerts
│   │   └── pages/
│   └── package.json
├── notebooks/               # Colab training notebooks
└── datasets/                # Put RWF-2000, Hockey Fight here
```

---

## Setup (Day 1)

### 1. Install PyTorch with CUDA (RTX 3050)
```bash
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121
```

### 2. Install backend deps
```bash
cd backend
pip install -r requirements.txt
```

### 3. Set your phone's IP in config.py
```python
# Open IP Webcam app on Android → note IP shown on screen
"camera_url": "http://YOUR_PHONE_IP:8080/video"
```
> Make sure phone and laptop are on the **same WiFi network**.

### 4. Run backend
```bash
cd backend
python main.py
# Server starts at http://localhost:8000
```

### 5. Run frontend (new terminal)
```bash
cd frontend
npm install
npm run dev
# Dashboard at http://localhost:3000
```

---

## 7-Day Build Plan

| Day | Task |
|-----|------|
| 1 | Camera setup + YOLO running on live feed |
| 2 | Pose estimation live overlay |
| 3 | Tension scoring algorithm tuning |
| 4 | Overnight Colab training on RWF-2000 |
| 5 | Swap in trained weights, fine-tune thresholds |
| 6 | React dashboard polish |
| 7 | Demo rehearsal + pitch prep |

---

## Datasets (for Colab training)

- **RWF-2000**: https://github.com/mchengny/RWF2000-Video-Database-for-Violence-Detection
- **Hockey Fight**: https://academictorrents.com/details/38d9ed996a5a75a039b84cf8a137be794e7cee89
- **UCF-Crime**: https://www.crcv.ucf.edu/projects/real-world/

---

## The Unique Angle (Pitch Key Point)

Most systems detect violence **after** it starts.  
Eagle Eye detects **tension** — proximity, aggressive posture, motion spikes — **30 seconds before** the first punch.

This is the difference between **reaction** and **prevention**.
