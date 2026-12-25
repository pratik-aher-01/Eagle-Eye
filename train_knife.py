"""
Eagle Eye — Knife Fine-tuning
Downloads knife dataset and merges with existing combined_weapons,
then retrains to improve knife detection.

Set ROBOFLOW_API_KEY in your environment, then run python train_knife.py.
"""

import os
import shutil
import yaml
from pathlib import Path
from ultralytics import YOLO

DST      = Path("datasets/weapons_with_knife")
RUNS_DIR = Path("runs/knife_finetune")
EPOCHS   = 50
BATCH    = 8
IMG_SIZE = 640

CLASSES = ["handgun", "knife", "pistol", "rifle", "shotgun", "sword", "bat"]


def download():
    print("\n[1/3] Downloading knife dataset...")
    try:
        from roboflow import Roboflow
    except ImportError:
        os.system("pip install roboflow")
        from roboflow import Roboflow

    api_key = os.environ.get("ROBOFLOW_API_KEY", "").strip()
    if not api_key:
        raise SystemExit("Set ROBOFLOW_API_KEY before downloading the knife dataset.")
    rf      = Roboflow(api_key=api_key)
    project = rf.workspace("deneme-4d02h").project("bicak-el-dahil")
    version = project.version(1)
    version.download("yolov8", location="datasets/knife_roboflow")
    print("  ✓ Knife dataset downloaded")

    # Check what classes it has
    for yaml_path in Path("datasets/knife_roboflow").rglob("*.yaml"):
        with open(yaml_path) as f:
            data = yaml.safe_load(f)
        print(f"  Knife classes: {data.get('names', [])}")
        break


def merge():
    print("\n[2/3] Merging datasets...")

    for split in ["train", "val"]:
        (DST / split / "images").mkdir(parents=True, exist_ok=True)
        (DST / split / "labels").mkdir(parents=True, exist_ok=True)

    total = 0

    # Source 1: existing combined_weapons (already has handgun/knife/pistol/rifle/shotgun/sword)
    for split in ["train", "val"]:
        src_img = Path("datasets/combined_weapons") / split / "images"
        src_lbl = Path("datasets/combined_weapons") / split / "labels"
        if not src_img.exists():
            continue
        for img in list(src_img.glob("*.jpg")) + list(src_img.glob("*.png")):
            lbl = src_lbl / (img.stem + ".txt")
            if not lbl.exists():
                continue
            # Remap: existing has 6 classes (0-5), keep as-is, clamp to max 6
            lines = open(lbl).readlines()
            new_lines = []
            for line in lines:
                parts = line.strip().split()
                if not parts or len(parts) < 5:
                    continue
                cls = int(parts[0])
                if cls >= len(CLASSES):
                    continue
                new_lines.append(line.strip())
            if not new_lines:
                continue
            shutil.copy(img, DST / split / "images" / ("ex_" + img.name))
            open(DST / split / "labels" / ("ex_" + img.stem + ".txt"), "w").write("\n".join(new_lines))
            total += 1

    # Source 2: knife dataset — remap all classes to knife (class 1)
    knife_src = Path("datasets/knife_roboflow")
    for split, src_split in [("train", "train"), ("val", "valid")]:
        src_img = knife_src / src_split / "images"
        src_lbl = knife_src / src_split / "labels"
        if not src_img.exists():
            # try 'val' instead of 'valid'
            src_img = knife_src / src_split.replace("valid", "val") / "images"
            src_lbl = knife_src / src_split.replace("valid", "val") / "labels"
        if not src_img.exists():
            print(f"  ⚠ Knife {split} not found at {src_img}")
            continue

        imgs = list(src_img.glob("*.jpg")) + list(src_img.glob("*.jpeg")) + list(src_img.glob("*.png"))
        print(f"  Knife {split}: {len(imgs)} images")

        for img in imgs:
            lbl = src_lbl / (img.stem + ".txt")
            if not lbl.exists():
                continue
            lines = open(lbl).readlines()
            new_lines = []
            for line in lines:
                parts = line.strip().split()
                if not parts or len(parts) < 5:
                    continue
                # Remap ALL knife classes → class 1 (knife)
                new_lines.append(f"1 {' '.join(parts[1:])}")
            if not new_lines:
                continue
            shutil.copy(img, DST / split / "images" / ("kn_" + img.name))
            open(DST / split / "labels" / ("kn_" + img.stem + ".txt"), "w").write("\n".join(new_lines))
            total += 1

    train_n = len(list((DST / "train" / "images").glob("*")))
    val_n   = len(list((DST / "val" / "images").glob("*")))
    print(f"  ✓ Total: {total} | Train: {train_n} | Val: {val_n}")
    return total > 0


def train():
    print(f"\n[3/3] Fine-tuning on knife + existing ({EPOCHS} epochs)...")

    yaml_data = {
        "path":  str(DST.resolve()),
        "train": "train/images",
        "val":   "val/images",
        "nc":    len(CLASSES),
        "names": CLASSES,
    }
    yaml_path = DST / "data.yaml"
    with open(yaml_path, "w") as f:
        yaml.dump(yaml_data, f, default_flow_style=False)
    print(f"  Classes: {CLASSES}\n")

    # Start from existing weapon model
    base = Path("backend/models/weapon_yolo.pt")
    model = YOLO(str(base) if base.exists() else "yolo11n.pt")

    results = model.train(
        data          = str(yaml_path),
        epochs        = EPOCHS,
        imgsz         = IMG_SIZE,
        batch         = BATCH,
        device        = 0,
        project       = str(RUNS_DIR),
        name          = "knife_ft",
        patience      = 15,
        workers       = 2,
        cache         = True,
        optimizer     = "AdamW",
        lr0           = 0.0003,   # low LR — gentle fine-tune
        lrf           = 0.01,
        warmup_epochs = 2,
        mosaic        = 1.0,
        fliplr        = 0.5,
        degrees       = 10.0,
        verbose       = True,
    )

    best = RUNS_DIR / "knife_ft" / "weights" / "best.pt"
    if best.exists():
        dest = Path("backend/models/weapon_yolo.pt")
        shutil.copy(best, dest)
        map50 = results.results_dict.get("metrics/mAP50(B)", 0)
        print(f"\n✅ Done! mAP50: {map50:.3f}")
        print(f"   Saved: {dest}")
        print(f"\n   Restart backend to load updated model.")
    else:
        print("⚠ best.pt not found")


if __name__ == "__main__":
    print("🦅 Eagle Eye — Knife Fine-tuning")
    print("=" * 50)
    download()
    ok = merge()
    if not ok:
        print("❌ Merge failed")
        exit(1)
    train()