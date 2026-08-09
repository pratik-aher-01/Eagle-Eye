"""
Eagle Eye Phase 2 — Weapon Detection Training
Converts guns dataset to YOLO format and trains YOLO11n.

Run: python train_weapons.py
"""

import os
import cv2
import shutil
import random
import yaml
from pathlib import Path
from ultralytics import YOLO

# ─────────────────────────────────────────────
SRC_IMAGES = Path("datasets/weapons_kaggle/Images")
SRC_LABELS = Path("datasets/weapons_kaggle/Labels")
DST        = Path("datasets/weapons_yolo")
RUNS_DIR   = Path("runs/weapons")
EPOCHS     = 50
BATCH      = 8       # small batch for 6GB VRAM
IMG_SIZE   = 640
TRAIN_SPLIT = 0.85
# ─────────────────────────────────────────────


def check_label_format():
    """Peek at first label file to understand format."""
    labels = list(SRC_LABELS.glob("*.txt"))
    if not labels:
        print("❌ No label files found")
        return None
    with open(labels[0]) as f:
        lines = f.read().strip().split('\n')
    print(f"Sample label file ({labels[0].name}):")
    for l in lines[:5]:
        print(f"  {l}")
    return lines


def convert_labels():
    """
    Convert from custom format to YOLO format.
    
    Custom format:
      Line 1: number of objects
      Next lines: x1 y1 x2 y2 (absolute pixel coords, top-left + bottom-right)
    
    YOLO format:
      class x_center y_center width height (all normalized 0-1)
    """
    print("\n[1/3] Converting labels to YOLO format...")

    # Create output dirs
    for split in ["train", "val"]:
        (DST / split / "images").mkdir(parents=True, exist_ok=True)
        (DST / split / "labels").mkdir(parents=True, exist_ok=True)

    images = list(SRC_IMAGES.glob("*.jpg")) + list(SRC_IMAGES.glob("*.jpeg")) + list(SRC_IMAGES.glob("*.png"))
    random.shuffle(images)
    split_idx = int(len(images) * TRAIN_SPLIT)

    converted = 0
    skipped   = 0

    for i, img_path in enumerate(images):
        split     = "train" if i < split_idx else "val"
        lbl_path  = SRC_LABELS / (img_path.stem + ".txt")

        if not lbl_path.exists():
            skipped += 1
            continue

        # Read image dimensions
        img = cv2.imread(str(img_path))
        if img is None:
            skipped += 1
            continue
        h, w = img.shape[:2]

        # Read label
        with open(lbl_path) as f:
            lines = f.read().strip().split('\n')

        # Try to detect format
        yolo_lines = []
        try:
            first = lines[0].strip().split()

            if len(first) == 1:
                # Custom format: first line = count, rest = coords
                n_objects = int(first[0])
                coord_lines = lines[1:n_objects+1]
            elif len(first) == 5 and all(0 <= float(v) <= 1 for v in first[1:]):
                # Already YOLO format
                coord_lines = lines
                for cl in coord_lines:
                    if cl.strip():
                        yolo_lines.append(cl.strip())
                # Skip conversion
                coord_lines = []
            else:
                # Assume all lines are coords (x1 y1 x2 y2)
                coord_lines = lines

            for line in coord_lines:
                parts = line.strip().split()
                if len(parts) < 4:
                    continue
                x1, y1, x2, y2 = float(parts[0]), float(parts[1]), float(parts[2]), float(parts[3])

                # Normalize
                xc = ((x1 + x2) / 2) / w
                yc = ((y1 + y2) / 2) / h
                bw = abs(x2 - x1) / w
                bh = abs(y2 - y1) / h

                # Clamp to [0,1]
                xc = max(0, min(1, xc))
                yc = max(0, min(1, yc))
                bw = max(0, min(1, bw))
                bh = max(0, min(1, bh))

                if bw > 0 and bh > 0:
                    yolo_lines.append(f"0 {xc:.6f} {yc:.6f} {bw:.6f} {bh:.6f}")

        except Exception as e:
            skipped += 1
            continue

        if not yolo_lines:
            skipped += 1
            continue

        # Copy image
        shutil.copy(img_path, DST / split / "images" / img_path.name)

        # Write YOLO label
        with open(DST / split / "labels" / (img_path.stem + ".txt"), "w") as f:
            f.write('\n'.join(yolo_lines))

        converted += 1

    train_count = len(list((DST / "train" / "images").glob("*")))
    val_count   = len(list((DST / "val" / "images").glob("*")))
    print(f"  ✓ Converted: {converted} | Skipped: {skipped}")
    print(f"  ✓ Train: {train_count} | Val: {val_count}")
    return converted > 0


def make_yaml():
    print("\n[2/3] Creating dataset.yaml...")
    data = {
        "path": str(DST.resolve()),
        "train": "train/images",
        "val":   "val/images",
        "nc":    1,
        "names": ["gun"]
    }
    yaml_path = DST / "data.yaml"
    with open(yaml_path, "w") as f:
        yaml.dump(data, f, default_flow_style=False)
    print(f"  ✓ Saved: {yaml_path}")
    return yaml_path


def train(yaml_path):
    print(f"\n[3/3] Training YOLO11n for {EPOCHS} epochs...")
    print(f"  Batch: {BATCH} | Size: {IMG_SIZE} | Device: RTX 3050\n")

    model   = YOLO("yolo11n.pt")
    results = model.train(
        data        = str(yaml_path),
        epochs      = EPOCHS,
        imgsz       = IMG_SIZE,
        batch       = BATCH,
        device      = 0,
        project     = str(RUNS_DIR),
        name        = "gun_detector",
        patience    = 15,
        workers     = 2,
        cache       = True,
        optimizer   = "AdamW",
        lr0         = 0.001,
        lrf         = 0.01,
        warmup_epochs = 3,
        mosaic      = 1.0,
        fliplr      = 0.5,
        degrees     = 15.0,
        scale       = 0.5,
        verbose     = True,
        save_period = 10,
    )

    best = RUNS_DIR / "gun_detector" / "weights" / "best.pt"
    if best.exists():
        dest = Path("backend/models/weapon_yolo.pt")
        shutil.copy(best, dest)
        map50 = results.results_dict.get('metrics/mAP50(B)', 0)
        print(f"\n✅ Training complete!")
        print(f"   mAP50: {map50:.3f}")
        print(f"   Weights: {dest}")
        if map50 > 0.6:
            print("   🎯 Good accuracy — ready for demo!")
        elif map50 > 0.4:
            print("   ⚠ Moderate accuracy — will work for demo with close-range detection")
        else:
            print("   ⚠ Low accuracy — dataset may be too small, but try for demo")
    else:
        print("⚠ best.pt not found — check runs/weapons folder")


if __name__ == "__main__":
    print("🦅 Eagle Eye Phase 2 — Weapon Detection Training")
    print("=" * 50)

    # Peek at label format first
    lines = check_label_format()
    if lines is None:
        exit(1)

    ok = convert_labels()
    if not ok:
        print("❌ Conversion failed — check dataset")
        exit(1)

    yaml_path = make_yaml()
    train(yaml_path)