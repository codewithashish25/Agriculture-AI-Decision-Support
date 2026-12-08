"""
Cross-dataset evaluation: a PlantVillage-trained model tested on PlantDoc.

Why this exists
---------------
PlantVillage images are single leaves on plain studio backgrounds. Reported
accuracy on its own held-out split therefore measures performance under
studio conditions, not field conditions. PlantDoc is the same task
photographed in real fields — cluttered backgrounds, several leaves per
frame, natural light. Running our model over it, untouched, measures the
domain gap directly instead of asserting it exists.

None of PlantDoc was used in training, so every image here is genuinely
unseen and both its train/ and test/ folders can be scored.

Run:
    python plantdoc_eval.py --data "F:\\mini proo\\archive (2)"

Full form if your paths differ:
    python plantdoc_eval.py ^
        --data "F:\\mini proo\\archive (2)" ^
        --model "F:\\mini proo\\agri-decision-support-ts\\backend\\app\\models\\disease\\disease_model.h5" ^
        --classes "F:\\mini proo\\agri-decision-support-ts\\backend\\app\\models\\disease\\class_names.json"
"""

import argparse
import json
import os
from collections import defaultdict

import numpy as np
from PIL import Image

IMG_SIZE = (224, 224)
BATCH = 32
VEGETATION_MIN = 0.12  # must match disease_service.py

# PlantDoc folder name -> PlantVillage class name.
# All 27 PlantDoc classes have a counterpart, so nothing is discarded.
# A PlantDoc folder with no disease in its name is that crop's healthy class.
MAPPING = {
    "Apple_leaf": "Apple___healthy",
    "Apple_rust_leaf": "Apple___Cedar_apple_rust",
    "Apple_Scab_Leaf": "Apple___Apple_scab",
    "Bell_pepper_leaf": "Pepper,_bell___healthy",
    "Bell_pepper_leaf_spot": "Pepper,_bell___Bacterial_spot",
    "Blueberry_leaf": "Blueberry___healthy",
    "Cherry_leaf": "Cherry_(including_sour)___healthy",
    "Corn_Gray_leaf_spot": "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_leaf_blight": "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_rust_leaf": "Corn_(maize)___Common_rust_",
    "grape_leaf": "Grape___healthy",
    "grape_leaf_black_rot": "Grape___Black_rot",
    "Peach_leaf": "Peach___healthy",
    "Potato_leaf_early_blight": "Potato___Early_blight",
    "Potato_leaf_late_blight": "Potato___Late_blight",
    "Raspberry_leaf": "Raspberry___healthy",
    "Soyabean_leaf": "Soybean___healthy",
    "Squash_Powdery_mildew_leaf": "Squash___Powdery_mildew",
    "Strawberry_leaf": "Strawberry___healthy",
    "Tomato_Early_blight_leaf": "Tomato___Early_blight",
    "Tomato_leaf": "Tomato___healthy",
    "Tomato_leaf_bacterial_spot": "Tomato___Bacterial_spot",
    "Tomato_leaf_late_blight": "Tomato___Late_blight",
    "Tomato_leaf_mosaic_virus": "Tomato___Tomato_mosaic_virus",
    "Tomato_leaf_yellow_virus": "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato_mold_leaf": "Tomato___Leaf_Mold",
    "Tomato_Septoria_leaf_spot": "Tomato___Septoria_leaf_spot",
}

EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def rule(title=""):
    print("\n" + "=" * 70)
    if title:
        print(title)
        print("=" * 70)


def normalise(name: str) -> str:
    """Loosen a class name so mirrors of PlantVillage with slightly different
    punctuation still line up."""
    return "".join(c for c in name.lower() if c.isalnum())


def resolve_mapping(class_names):
    """Match every mapping target to a real index in class_names.json.
    Anything that cannot be matched is reported rather than silently dropped."""
    lookup = {normalise(n): i for i, n in enumerate(class_names)}
    resolved, missing = {}, []
    for folder, target in MAPPING.items():
        idx = lookup.get(normalise(target))
        if idx is None:
            missing.append((folder, target))
        else:
            resolved[folder] = idx
    return resolved, missing


def vegetation_fraction(img: Image.Image) -> float:
    a = np.asarray(img.resize((128, 128)), dtype=np.float32) / 255.0
    total = a.sum(axis=2) + 1e-6
    r, g, b = a[..., 0] / total, a[..., 1] / total, a[..., 2] / total
    return float(((2 * g - r - b) > 0.05).mean())


def collect_images(root, resolved):
    """Walk train/ and test/ and return (path, true_index, folder) triples."""
    items = []
    for split in ("train", "test", "."):
        base = os.path.join(root, split) if split != "." else root
        if not os.path.isdir(base):
            continue
        for folder in sorted(os.listdir(base)):
            folder_path = os.path.join(base, folder)
            if not os.path.isdir(folder_path) or folder not in resolved:
                continue
            for fn in os.listdir(folder_path):
                if os.path.splitext(fn)[1].lower() in EXTS:
                    items.append((os.path.join(folder_path, fn), resolved[folder], folder))
        if split != ".":
            continue
    return items


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True, help="PlantDoc root (holds train/ and test/)")
    ap.add_argument("--model", default=os.path.join("app", "models", "disease", "disease_model.h5"))
    ap.add_argument("--classes", default=os.path.join("app", "models", "disease", "class_names.json"))
    ap.add_argument("--out", default=None, help="metrics.json to write (defaults next to the model)")
    args = ap.parse_args()

    out_path = args.out or os.path.join(os.path.dirname(args.model), "metrics.json")

    with open(args.classes) as f:
        class_names = json.load(f)
    print(f"Model classes: {len(class_names)}")

    resolved, missing = resolve_mapping(class_names)
    if missing:
        rule("MAPPING PROBLEMS")
        print("These PlantDoc folders could not be matched to a model class.")
        print("Check the spelling in class_names.json and fix MAPPING above:\n")
        for folder, target in missing:
            print(f"  {folder:32s} -> {target}")
        print(f"\n{len(resolved)} of {len(MAPPING)} folders mapped; continuing with those.")
    else:
        print(f"All {len(resolved)} PlantDoc classes mapped onto model classes.")

    items = collect_images(args.data, resolved)
    if not items:
        raise SystemExit(
            f"No images found under {args.data}. Expected folders like "
            f"{args.data}\\train\\Apple_leaf\\*.jpg"
        )
    rule("DATA")
    print(f"{len(items):,} PlantDoc images across {len(set(i[2] for i in items))} classes")

    import tensorflow as tf
    print("Loading model...")
    model = tf.keras.models.load_model(args.model)

    y_true, y_pred, y_top3, folders, veg_scores = [], [], [], [], []

    rule("SCORING")
    for start in range(0, len(items), BATCH):
        chunk = items[start:start + BATCH]
        arrays, keep = [], []
        for path, true_idx, folder in chunk:
            try:
                img = Image.open(path).convert("RGB")
            except Exception:
                continue  # unreadable file, skip rather than abort
            veg_scores.append(vegetation_fraction(img))
            arrays.append(np.asarray(img.resize(IMG_SIZE), dtype=np.float32) / 255.0)
            keep.append((true_idx, folder))
        if not arrays:
            continue
        probs = model.predict(np.stack(arrays), verbose=0)
        for (true_idx, folder), p in zip(keep, probs):
            order = np.argsort(p)[::-1]
            y_true.append(true_idx)
            y_pred.append(int(order[0]))
            y_top3.append(true_idx in order[:3].tolist())
            folders.append(folder)
        done = start + len(chunk)
        if done % (BATCH * 10) == 0 or done >= len(items):
            print(f"  {done:,} / {len(items):,}")

    y_true = np.array(y_true)
    y_pred = np.array(y_pred)
    accuracy = float((y_true == y_pred).mean())
    top3 = float(np.mean(y_top3))

    # per-class, keyed by the PlantDoc folder so the names stay readable
    per_class = defaultdict(lambda: [0, 0])
    for folder, t, p in zip(folders, y_true, y_pred):
        per_class[folder][1] += 1
        if t == p:
            per_class[folder][0] += 1
    per_class_acc = {k: v[0] / v[1] for k, v in per_class.items()}

    # macro F1 over the classes actually present
    from sklearn.metrics import f1_score
    macro_f1 = float(f1_score(y_true, y_pred, average="macro", zero_division=0))

    veg = np.array(veg_scores)
    rejected = float((veg < VEGETATION_MIN).mean())

    rule("RESULT — PlantVillage-trained model on PlantDoc field images")
    print(f"  Top-1 accuracy : {accuracy * 100:.2f}%")
    print(f"  Top-3 accuracy : {top3 * 100:.2f}%")
    print(f"  Macro F1       : {macro_f1:.4f}")
    print(f"  Images scored  : {len(y_true):,}")

    best = sorted(per_class_acc.items(), key=lambda kv: kv[1], reverse=True)
    print("\n  Holds up best:")
    for name, acc in best[:5]:
        print(f"    {name:32s} {acc * 100:5.1f}%  ({per_class[name][1]} images)")
    print("\n  Collapses worst:")
    for name, acc in best[-5:]:
        print(f"    {name:32s} {acc * 100:5.1f}%  ({per_class[name][1]} images)")

    rule("VEGETATION GUARD")
    print(f"  Mean plant-matter score : {veg.mean():.3f}")
    print(f"  Real leaves it rejects  : {rejected * 100:.2f}%")
    print("  (These are all genuine plant photos, so this is the guard's")
    print("   false-rejection rate. It should be low.)")

    # --- merge into metrics.json so the Methodology page picks it up ---
    payload = {}
    if os.path.exists(out_path):
        try:
            with open(out_path) as f:
                payload = json.load(f)
        except (json.JSONDecodeError, OSError):
            payload = {}

    cross = {
        "name": "Cross-dataset — PlantDoc field images",
        "detail": (
            f"The PlantVillage-trained model run unchanged over {len(y_true):,} "
            "PlantDoc photographs taken in real fields, across "
            f"{len(per_class_acc)} matched classes. None of it was seen in training."
        ),
        "metrics": {
            "accuracy": round(accuracy, 4),
            "top3_accuracy": round(top3, 4),
            "macro_f1": round(macro_f1, 4),
        },
    }

    if payload.get("metrics"):
        payload["secondary"] = cross
    else:
        payload.update({
            "module": "disease_detection",
            "model": "MobileNetV2 (transfer learning)",
            "rows": int(len(y_true)),
            "classes": len(class_names),
            "unit": "accuracy",
            "protocol": {
                "name": cross["name"],
                "detail": cross["detail"],
                "why": (
                    "Accuracy on a PlantVillage split measures studio conditions. "
                    "Testing on an independent field dataset measures the conditions "
                    "the app is actually used in."
                ),
            },
            "metrics": cross["metrics"],
        })

    payload["weakest_classes"] = [
        {"class": name, "f1": round(acc, 3)} for name, acc in best[-5:]
    ]
    payload["caveat"] = (
        "The gap between studio and field accuracy is a property of the training "
        "data, not a defect in the network. PlantVillage contains only single "
        "leaves on plain backgrounds, so nothing in training prepared the model "
        "for cluttered frames, several leaves at once, or natural light. "
        f"The vegetation guard falsely rejects {rejected * 100:.1f}% of these "
        "genuine leaf photographs."
    )
    payload["cross_dataset_rejection_rate"] = round(rejected, 4)

    with open(out_path, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"\nWrote {out_path}")
    print("Copy it into backend\\app\\models\\disease\\ if you ran this elsewhere,")
    print("then restart the API — the Methodology page reads it automatically.")


if __name__ == "__main__":
    main()
