<p align="center">
  <img src="docs/assets/logo.png" alt="Eagle Eye Logo" width="220" />
</p>

<h1 align="center">🦅 Eagle Eye — AI Public Safety System</h1>

<p align="center">
  <b>Real-Time Violence & Pre-Violence Tension Detection Platform</b>
</p>

<p align="center">
  <a href="https://www.python.org/"><img src="https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white" alt="Python"></a>
  <a href="https://fastapi.tiangolo.com/"><img src="https://img.shields.io/badge/FastAPI-0.109%2B-009688?logo=fastapi&logoColor=white" alt="FastAPI"></a>
  <a href="https://react.dev/"><img src="https://img.shields.io/badge/React-18-61DAFB?logo=react&logoColor=black" alt="React"></a>
  <a href="https://pytorch.org/"><img src="https://img.shields.io/badge/PyTorch-CUDA%2012.1-EE4C2C?logo=pytorch&logoColor=white" alt="PyTorch"></a>
  <a href="https://github.com/ultralytics/ultralytics"><img src="https://img.shields.io/badge/YOLO-v11n%20%7C%20v8n--pose-00FFFF?logo=ultralytics&logoColor=black" alt="YOLO"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License"></a>
</p>

> **From Reaction to Prevention:** Eagle Eye is an edge-ready, multi-modal AI surveillance platform that detects **pre-violence tension up to 30 seconds before physical escalation occurs** using real-time skeleton pose estimation, spatial proximity scoring, and neural object tracking.

---

## 🌟 The Core Pitch: Why Eagle Eye?

Traditional security camera setups are **reactive**—they record violence after it has already occurred. **Eagle Eye** shifts the paradigm to **prevention** by monitoring subtle pre-conflict indicators:

- 📐 **Aggressive Posture & Motion Spikes** via YOLO pose keypoint tracking.
- 📏 **Spatial Proximity & Rapid Closure** between individuals.
- ⚡ **Real-time Risk Scoring** computed on live video streams (30+ FPS on edge GPUs).
- 📱 **Automated Telegram Alerters** with instant face capture snapshots sent directly to security personnel.

---

## ✨ Key Features

| Feature | Description |
| :--- | :--- |
| **🧠 Pre-Violence Tension Engine** | Custom algorithm measuring spatial proximity, body telemetry, and rapid movement velocity to score tension levels before violence breaks out. |
| **🎯 Object & Threat Detection** | High-speed YOLO11n object detector tuned to detect persons, weapons (knives, firearms), and physical fights. |
| **🦴 Pose Keypoint Estimation** | YOLOv8n-pose tracking skeleton keypoints (arms raised, aggressive stance, rapid motion patterns). |
| **🧳 Abandoned Object Detection** | Identifies stationary unattended items/luggage exceeding configurable time thresholds (e.g., >5 seconds). |
| **📸 Automatic Face Capture** | Extracts and logs clear face snapshots of individuals involved during high-alert events. |
| **📱 Telegram Instant Alerter** | Sends automated warning messages with live snapshot attachments to security teams on Telegram. |
| **💻 Live React Dashboard** | High-performance WebSockets web UI featuring real-time video streaming, dynamic tension meters, and event logs. |

---

## 🏗️ System Architecture

```
                       ┌─────────────────────────┐
                       │  IP Webcam / CCTV Stream│
                       └────────────┬────────────┘
                                    │ (RTSP / HTTP Stream)
                                    ▼
                       ┌─────────────────────────┐
                       │   FastAPI Core Engine   │
                       └────────────┬────────────┘
                                    │
         ┌──────────────────────────┼──────────────────────────┐
         ▼                          ▼                          ▼
 ┌───────────────┐          ┌───────────────┐          ┌───────────────┐
 │   YOLO11n     │          │  YOLOv8-Pose  │          │  Abandoned    │
 │ Threat/Weapon │          │  Skeleton     │          │  Object Mod.  │
 └───────┬───────┘          └───────┬───────┘          └───────┬───────┘
         │                          │                          │
         └──────────────────────────┼──────────────────────────┘
                                    ▼
                       ┌─────────────────────────┐
                       │  TensionScorer Engine   │
                       │  (Proximity + Posture)  │
                       └────────────┬────────────┘
                                    │
         ┌──────────────────────────┴──────────────────────────┐
         ▼                                                     ▼
┌─────────────────────────┐                           ┌─────────────────┐
│ WebSockets Broadcast    │                           │ Telegram Bot    │
│ (React Live Dashboard)  │                           │ Snapshot Alerts │
└─────────────────────────┘                           └─────────────────┘
```

---

## 📁 Repository Structure

```
eagle-eye/
├── backend/
│   ├── main.py                  # FastAPI server & WebSocket broadcast router
│   ├── config.py                # System parameters, threshold configs, camera URLs
│   ├── requirements.txt         # Backend Python dependencies
│   ├── core/
│   │   ├── detector.py          # YOLO11n violence & threat detection module
│   │   ├── pose_estimator.py    # YOLOv8n-pose skeleton tracking
│   │   ├── tension_scorer.py    # Custom pre-violence tension scoring algorithm
│   │   ├── alert_manager.py     # Alert level state machine & cooldowns
│   │   ├── violence_classifier.py# Secondary deep learning classifier
│   │   ├── abandoned_object_detector.py # Unattended luggage tracking
│   │   ├── face_capture.py      # Face extraction & snapshot logger
│   │   └── telegram_alerter.py  # Telegram bot alert integration
│   ├── utils/
│   │   ├── camera.py            # Multithreaded OpenCV camera feed handling
│   │   └── logger.py            # Structured application logging
│   └── models/                  # Directory for local model weights (.pt)
├── frontend/
│   ├── src/
│   │   ├── components/          # Dashboard, LiveFeed, TensionMeter, AlertPanel
│   │   ├── hooks/               # useWebSocket, useAlerts
│   │   └── pages/               # Main application views
│   ├── package.json             # Frontend React dependencies
│   └── vite.config.js           # Vite development server settings
├── notebooks/                   # Google Colab notebooks for GPU cloud training
├── train_weapons.py             # Custom training pipeline for weapon detection
├── train_knife.py               # Knife fine-tuning script
├── merge_and_train.py           # Multi-dataset fusion and model training
└── download_weapons.py          # Utility script to download weapon weights/data
```

---

## ⚡ Quick Start & Installation

### Prerequisites
- **Python**: 3.10 or higher
- **Node.js**: v18.x or higher
- **GPU (Recommended)**: NVIDIA GPU with CUDA support (tested on RTX 3050 / i5 12th Gen)

---

### 1. Backend Setup

```bash
# Clone the repository
git clone https://github.com/pratik-aher-01/Eagle-Eye.git
cd Eagle-Eye

# Create and activate a Python Virtual Environment
python -m venv venv

# On Windows:
.\venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install PyTorch with CUDA 12.1 acceleration
pip install torch torchvision --index-url https://download.pytorch.org/whl/cu121

# Install backend requirements
cd backend
pip install -r requirements.txt
```

#### 📥 Download Pre-Trained Model Weights (v1.0.0 Release)
Pre-trained model weights are hosted on the official [Eagle Eye v1.0.0 Release Page](https://github.com/pratik-aher-01/Eagle-Eye/releases/tag/v1.0.0). Download the weights below and place them into `backend/models/`:

| Model File | Description | Download Link |
| :--- | :--- | :--- |
| **`weapon_yolo.pt`** | Custom Fine-Tuned Weapon & Threat Detector | [📥 Download (5.2 MB)](https://github.com/pratik-aher-01/Eagle-Eye/releases/download/v1.0.0/weapon_yolo.pt) |
| **`yolo11n.pt`** | YOLOv11 Base Person & Violence Detector | [📥 Download (5.4 MB)](https://github.com/pratik-aher-01/Eagle-Eye/releases/download/v1.0.0/yolo11n.pt) |
| **`yolov8n-pose.pt`** | YOLOv8 Skeleton Pose Estimator | [📥 Download (6.5 MB)](https://github.com/pratik-aher-01/Eagle-Eye/releases/download/v1.0.0/yolov8n-pose.pt) |

*Or download automatically via terminal:*
```bash
# Navigate to backend models directory
cd backend/models

# Download weights directly from GitHub Release v1.0.0
curl -L -O https://github.com/pratik-aher-01/Eagle-Eye/releases/download/v1.0.0/weapon_yolo.pt
curl -L -O https://github.com/pratik-aher-01/Eagle-Eye/releases/download/v1.0.0/yolo11n.pt
curl -L -O https://github.com/pratik-aher-01/Eagle-Eye/releases/download/v1.0.0/yolov8n-pose.pt
```

#### Configure Camera Stream & Alerts
Edit `backend/config.py` to set up your video feed (RTSP stream, local webcam index `0`, or IP Webcam URL):

```python
CONFIG = {
    # For Android IP Webcam app or RTSP IP Camera stream:
    "camera_url": "http://192.168.1.5:8080/video", 
    "telegram_bot_token": "YOUR_TELEGRAM_BOT_TOKEN",
    "telegram_chat_id": "YOUR_TELEGRAM_CHAT_ID",
    "tension_threshold": 0.75,
}
```

#### Launch Backend Server
```bash
python main.py
```
> The FastAPI server runs at `http://localhost:8000` with interactive API docs at `http://localhost:8000/docs`.

---

### 2. Frontend Setup

Open a new terminal window:

```bash
cd frontend

# Install Node modules
npm install

# Start development server
npm run dev
```
> Access the live interactive dashboard at `http://localhost:3000`.

---

## 📊 Datasets & Model Training

Eagle Eye models were trained and fine-tuned using public benchmark datasets:

| Dataset | Focus | Source Link |
| :--- | :--- | :--- |
| **RWF-2000** | Real-World Fighting Videos (2,000 clips) | [GitHub Database](https://github.com/mchengny/RWF2000-Video-Database-for-Violence-Detection) |
| **Hockey Fight** | Action & Aggression Benchmark | [Academic Torrents](https://academictorrents.com/details/38d9ed996a5a75a039b84cf8a137be794e7cee89) |
| **UCF-Crime** | Anomaly & Weapon Detection in CCTV | [UCF CRCV](https://www.crcv.ucf.edu/projects/real-world/) |

Custom training scripts are included in the repository root:
- Run `python train_weapons.py` to train on customized weapon classes.
- Run `python merge_and_train.py` to merge multiple datasets for unified YOLO model training.
- Check `notebooks/` for Google Colab notebooks configured for free T4/A100 GPU training.

---

## 🛰️ API & WebSocket Documentation

- **WebSocket Stream**: `ws://localhost:8000/ws`
  - Broadcasts live frame payload containing base64 encoded frame, detected bounding boxes, skeleton pose coordinates, tension score (0.0 to 1.0), and active alerts.
- **REST Endpoints**:
  - `GET /health` — Check server and model initialization status.
  - `GET /api/alerts` — Fetch recent security alert logs and face capture snapshots.

---

## 📜 Hardware Benchmarks

Target Hardware: **Intel Core i5 (12th Gen) + NVIDIA RTX 3050 (4GB VRAM)**

| Pipeline Stage | Processing Latency | FPS (CUDA) |
| :--- | :--- | :--- |
| Frame Decoding & Preprocessing | 2.1 ms | 450 FPS |
| YOLO11n Threat Detection | 6.8 ms | 147 FPS |
| YOLOv8n-Pose Estimation | 8.2 ms | 121 FPS |
| Tension Scoring & WebSockets Broadcast | 1.5 ms | 660 FPS |
| **Total End-to-End Pipeline** | **~18.6 ms** | **~53.7 FPS** |

---

## 🤝 Contributing

Contributions are welcome! If you'd like to improve the tension scoring algorithm, add new detection classes, or enhance the dashboard UI:

1. Fork the Project
2. Create your Feature Branch (`git checkout -b feature/AmazingFeature`)
3. Commit your Changes (`git commit -m 'Add some AmazingFeature'`)
4. Push to the Branch (`git push origin feature/AmazingFeature`)
5. Open a Pull Request

---

## 📄 License

Distributed under the **MIT License**. See `LICENSE` for more information.

---

<p align="center">
  Built with ❤️ for AI & DS Public Safety Innovation.
</p>
