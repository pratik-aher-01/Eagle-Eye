"""
Eagle Eye — Weapon Dataset Downloader
Run: python download_weapons.py
"""

import os
from pathlib import Path

API_KEY = "lQvbs1GIj9Q4ZGl6ZPgM"  # ← paste your Roboflow private key here

DATASET_PATH = Path("datasets/weapons")


def download():
    if API_KEY == "YOUR_API_KEY":
        print("❌ Paste your Roboflow private API key in this file first.")
        return

    try:
        from roboflow import Roboflow
    except ImportError:
        os.system("pip install roboflow")
        from roboflow import Roboflow

    print("🔫 Downloading weapon detection dataset...")

    rf = Roboflow(api_key=API_KEY)
    project = rf.workspace("finalyrproject-ui6lv").project("weapon-detection-lin4o")

    # Get latest version
    versions = project.versions()
    version = project.version(versions[-1].version)
    dataset = version.download("yolov8", location=str(DATASET_PATH))

    print(f"\n✅ Downloaded to: {dataset.location}")
    print("   Now run: python train_weapons.py")


if __name__ == "__main__":
    download()