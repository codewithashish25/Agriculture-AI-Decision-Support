"""
Crop recommendation — rebuilt training script.

Place at:  src/crop_recommendation/train_v2.py
Run with:  python src/crop_recommendation/train_v2.py

The original reported 99.55% from a single 80/20 split. That number is
real but it is also what almost every notebook on this dataset gets: the
22 crops occupy well-separated regions of the feature space, so the task
is close to trivial. Reporting it without that context invites the
question "so what did the model actually learn?"

What changes:

1. 5-FOLD CROSS-VALIDATION instead of one split. With 2,200 rows a single
   split is noisy — one lucky partition can swing the number. Reporting
   mean and standard deviation across five folds is the honest form.

2. PER-CLASS RESULTS. Overall accuracy hides which crops get confused.
   The confusion pairs are the interesting finding here.

3. A NOISE STRESS TEST. Real soil readings are imprecise. Accuracy is
   re-measured with progressively noisier inputs, which says something
   about field usefulness that a clean-data score never can.
"""

import json
import os
import sys

import joblib
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBClassifier

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

try:
    from .utils import load_dataset, ensure_model_dir, FEATURE_COLUMNS, LABEL_COLUMN, MODEL_DIR
except ImportError:
    from utils import load_dataset, ensure_model_dir, FEATURE_COLUMNS, LABEL_COLUMN, MODEL_DIR

from eval_common import print_header, write_metrics

NOISE_LEVELS = [0.05, 0.10, 0.20]


def main():
    ensure_model_dir()
    df = load_dataset()

    X = df[FEATURE_COLUMNS].values
    encoder = LabelEncoder()
    y = encoder.fit_transform(df[LABEL_COLUMN])

    print_header("DATA")
    print(f"Rows: {len(df):,}   Crops: {len(encoder.classes_)}")
    print(f"Rows per crop: {np.bincount(y).min()} to {np.bincount(y).max()}")

    candidates = {
        "Random Forest": RandomForestClassifier(
            n_estimators=300, min_samples_leaf=1, n_jobs=-1, random_state=42
        ),
        "XGBoost": XGBClassifier(
            n_estimators=300, max_depth=6, learning_rate=0.1,
            subsample=0.9, colsample_bytree=0.9,
            eval_metric="mlogloss", n_jobs=-1, random_state=42,
        ),
    }

    print_header("5-FOLD CROSS-VALIDATION")
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    cv_results = {}
    for name, model in candidates.items():
        scores = cross_val_score(model, X, y, cv=cv, scoring="accuracy", n_jobs=-1)
        cv_results[name] = (float(scores.mean()), float(scores.std()))
        print(f"  {name:15s} {scores.mean() * 100:.2f}% (+/- {scores.std() * 100:.2f})")

    best_name = max(cv_results, key=lambda k: cv_results[k][0])
    best_model = candidates[best_name]
    mean_acc, std_acc = cv_results[best_name]
    print(f"\nBest: {best_name}")

    # a held-out split purely to produce a readable per-class report
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )
    best_model.fit(X_tr, y_tr)
    preds = best_model.predict(X_te)

    print_header("PER-CLASS REPORT (held-out 20%)")
    print(classification_report(y_te, preds, target_names=encoder.classes_, zero_division=0))

    cm = confusion_matrix(y_te, preds)
    confusions = []
    for i in range(len(cm)):
        for j in range(len(cm)):
            if i != j and cm[i][j] > 0:
                confusions.append(
                    {"actual": str(encoder.classes_[i]),
                     "predicted": str(encoder.classes_[j]),
                     "count": int(cm[i][j])}
                )
    confusions.sort(key=lambda c: c["count"], reverse=True)
    if confusions:
        print("Crops the model mixes up:")
        for c in confusions[:8]:
            print(f"  {c['actual']} -> {c['predicted']} ({c['count']}x)")
    else:
        print("No misclassifications in this split — the classes barely overlap.")

    # --- noise stress test ---
    print_header("NOISE STRESS TEST")
    print("Soil test kits and weather stations are not exact. Gaussian noise")
    print("is added to every input as a percentage of that feature's spread:\n")
    rng = np.random.default_rng(42)
    stds = X_tr.std(axis=0)
    noise_results = []
    for level in NOISE_LEVELS:
        noisy = X_te + rng.normal(0, stds * level, X_te.shape)
        acc = float(accuracy_score(y_te, best_model.predict(noisy)))
        noise_results.append({"noise": level, "accuracy": round(acc, 4)})
        print(f"  +/-{int(level * 100):2d}% noise   {acc * 100:.2f}%")

    # --- refit on everything and save ---
    best_model.fit(X, y)
    joblib.dump(best_model, os.path.join(MODEL_DIR, "crop_model.pkl"))
    joblib.dump(encoder, os.path.join(MODEL_DIR, "label_encoder.pkl"))
    print(f"\nRefit on all {len(df):,} rows and saved.")

    importances = sorted(
        zip(FEATURE_COLUMNS, best_model.feature_importances_),
        key=lambda t: t[1], reverse=True,
    )
    print("\nFeature importance:")
    for name, score in importances:
        print(f"  {name:14s} {score:.3f}")

    write_metrics(
        MODEL_DIR,
        {
            "module": "crop_recommendation",
            "model": best_name,
            "rows": int(len(df)),
            "classes": int(len(encoder.classes_)),
            "unit": "accuracy",
            "protocol": {
                "name": "5-fold stratified cross-validation",
                "detail": "Every row is used for testing exactly once; the score is the mean across five folds.",
                "why": "With only 2,200 rows a single split is noisy — the spread across folds matters as much as the mean.",
            },
            "metrics": {
                "accuracy": round(mean_acc, 4),
                "accuracy_std": round(std_acc, 4),
            },
            "noise_robustness": noise_results,
            "confusions": confusions[:8],
            "features": FEATURE_COLUMNS,
            "feature_importance": [
                {"feature": n, "importance": round(float(s), 4)} for n, s in importances
            ],
            "caveat": "This dataset's 22 crops occupy well-separated regions of the feature space, so high accuracy is expected rather than remarkable. The noise test is the more informative result.",
        },
    )


if __name__ == "__main__":
    main()
