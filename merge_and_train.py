"""
Eagle Eye Phase 2 — Combined Weapon Detector
Merges weapons (Roboflow, 5 classes) + weapons_yolo (gun, converted)
into one dataset and retrains YOLO11n.

Final classes: handgun, knife, pistol, rifle, shotgun
All map to PRIMARY threat in Eagle Eye.

Run: python merge_and_train.py
"""

import os
import cv2
import shutil
import random
import yaml
from pathlib import Path
from ultralytics import YOLO

# ─────────────────────────────────────────────
# SOURCES
# ─────────────────────────────────────────────
SOURCES = [
    # (images_dir, labels_dir, class_id_map)
    # class_id_map: {old_id: new_id} — remaps class IDs to unified set
    {
        "name": "weapons_roboflow",
        "train_images": Path("datasets/weapons/train/images"),
        "train_labels": Path("datasets/weapons/train/labels"),
        "val_images":   Path("datasets/weapons/valid/images"),
        "val_labels":   Path("datasets/weapons/valid/labels"),
        # Already has: 0=handgun, 1=knife, 2=pistol, 3=rifle, 4=shotgun
        "remap": {0: 0, 1: 1, 2: 2, 3: 3, 4: 4},
    },
    {
        "name": "weapons_kaggle_converted",
        "train_images": Path("datasets/weapons_yolo/train/images"),
        "train_labels": Path("datasets/weapons_yolo/train/labels"),
        "val_images":   Path("datasets/weapons_yolo/val/images"),
        "val_labels":   Path("datasets/weapons_yolo/val/labels"),
        # Was class 0=gun → remap to 0=handgun
        "remap": {0: 0},
    },
    {
    "name": "weapons_secondary",
    "train_images": Path("datasets/weapons_secondary/weapon_detection/train/images"),
    "train_labels": Path("datasets/weapons_secondary/weapon_detection/train/labels"),
    "val_images":   Path("datasets/weapons_secondary/weapon_detection/val/images"),
    "val_labels":   Path("datasets/weapons_secondary/weapon_detection/val/labels"),
    # class 0 = Automatic Rifle → remap to 3=rifle
    "remap": {0: 3},
},
]

# ─────────────────────────────────────────────
# OUTPUT
# ─────────────────────────────────────────────
DST      = Path("datasets/combined_weapons")
RUNS_DIR = Path("runs/weapons_combined")
EPOCHS   = 60
BATCH    = 8
IMG_SIZE = 640

CLASSES = ["handgun", "knife", "pistol", "rifle", "shotgun", "sword"]


def merge():
    print("\n[1/3] Merging datasets...")

    for split in ["train", "val"]:
        (DST / split / "images").mkdir(parents=True, exist_ok=True)
        (DST / split / "labels").mkdir(parents=True, exist_ok=True)

    total = 0

    for src in SOURCES:
        for split in ["train", "val"]:
            img_dir = src[f"{split}_images"]
            lbl_dir = src[f"{split}_labels"]
            remap   = src["remap"]

            if not img_dir.exists():
                print(f"  ⚠ Not found: {img_dir} — skipping")
                continue

            images = list(img_dir.glob("*.jpg")) + list(img_dir.glob("*.jpeg")) + list(img_dir.glob("*.png"))

            for img_path in images:
                lbl_path = lbl_dir / (img_path.stem + ".txt")
                if not lbl_path.exists():
                    continue

                # Read and remap label class IDs
                with open(lbl_path) as f:
                    lines = f.readlines()

                new_lines = []
                for line in lines:
                    parts = line.strip().split()
                    if len(parts) < 5:
                        continue
                    old_cls = int(parts[0])
                    new_cls = remap.get(old_cls, old_cls)
                    new_lines.append(f"{new_cls} {' '.join(parts[1:])}")

                if not new_lines:
                    continue

                # Copy with unique name to avoid collisions
                prefix   = src["name"][:8]
                new_stem = f"{prefix}_{img_path.stem}"
                out_img  = DST / split / "images" / (new_stem + img_path.suffix)
                out_lbl  = DST / split / "labels" / (new_stem + ".txt")

                shutil.copy(img_path, out_img)
                with open(out_lbl, "w") as f:
                    f.write("\n".join(new_lines))

                total += 1

    train_count = len(list((DST / "train" / "images").glob("*")))
    val_count   = len(list((DST / "val" / "images").glob("*")))
    print(f"  ✓ Total merged: {total}")
    print(f"  ✓ Train: {train_count} | Val: {val_count}")
    return total > 0


def make_yaml():
    print("\n[2/3] Creating dataset.yaml...")
    data = {
        "path": str(DST.resolve()),
        "train": "train/images",
        "val":   "val/images",
        "nc":    len(CLASSES),
        "names": CLASSES,
    }
    yaml_path = DST / "data.yaml"
    with open(yaml_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)
    print(f"  ✓ Classes: {CLASSES}")
    print(f"  ✓ Saved: {yaml_path}")
    return yaml_path


def train(yaml_path):
    print(f"\n[3/3] Training combined weapon detector ({EPOCHS} epochs)...")
    print(f"  Starting from previous gun weights for better accuracy\n")

    # Start from our already-trained gun model for faster convergence
    prev_weights = Path("backend/models/weapon_yolo.pt")
    start_model  = str(prev_weights) if prev_weights.exists() else "yolo11n.pt"
    print(f"  Base model: {start_model}")

    model   = YOLO(start_model)
    results = model.train(
        data          = str(yaml_path),
        epochs        = EPOCHS,
        imgsz         = IMG_SIZE,
        batch         = BATCH,
        device        = 0,
        project       = str(RUNS_DIR),
        name          = "combined_detector",
        patience      = 20,
        workers       = 2,
        cache         = True,
        optimizer     = "AdamW",
        lr0           = 0.0005,   # lower LR since we're fine-tuning
        lrf           = 0.01,
        warmup_epochs = 3,
        mosaic        = 1.0,
        fliplr        = 0.5,
        degrees       = 15.0,
        scale         = 0.5,
        hsv_h         = 0.015,
        hsv_s         = 0.7,
        hsv_v         = 0.4,
        verbose       = True,
        save_period   = 10,
    )

    best = RUNS_DIR / "combined_detector" / "weights" / "best.pt"
    if best.exists():
        dest = Path("backend/models/weapon_yolo.pt")
        shutil.copy(best, dest)
        map50 = results.results_dict.get("metrics/mAP50(B)", 0)

        print(f"\n✅ Training complete!")
        print(f"   mAP50: {map50:.3f}")
        print(f"   Weights saved: {dest}")
        print(f"   Classes: {CLASSES}")

        if map50 > 0.65:
            print("   🎯 Excellent — ready for demo!")
        elif map50 > 0.45:
            print("   ⚠ Good — will detect most weapons at close range")
        else:
            print("   ⚠ Low — more data needed for production use")

        print("""
Eagle Eye will now detect:
  🔴 handgun  — PRIMARY threat → score 0.80
  🔴 knife    — PRIMARY threat → score 0.80
  🔴 pistol   — PRIMARY threat → score 0.80
  🔴 rifle    — PRIMARY threat → score 0.80
  🔴 shotgun  — PRIMARY threat → score 0.80

Restart backend to load new weights.
""")
    else:
        print("⚠ best.pt not found — check runs/weapons_combined")


if __name__ == "__main__":
    print("🦅 Eagle Eye Phase 2 — Combined Weapon Detector")
    print("=" * 50)

    ok = merge()
    if not ok:
        print("❌ Merge failed — check dataset paths")
        exit(1)

    yaml_path = make_yaml()
    train(yaml_path)