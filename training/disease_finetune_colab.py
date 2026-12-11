"""
Disease detection — rebuilt training script for Google Colab.

Run in a Colab notebook with a GPU runtime, after the PlantVillage dataset
is downloaded via the Kaggle API (same as before).

What changes from the original 5-epoch run:

1. TWO-PHASE TRAINING. The original froze MobileNetV2 entirely and trained
   only the new head for 5 epochs. That teaches the classifier to read
   ImageNet features, but never adapts those features to leaves. Phase 2
   unfreezes the top of the base at a very low learning rate, which is
   where most of the remaining accuracy lives.

2. STRONGER AUGMENTATION AIMED AT THE KNOWN WEAKNESS. The documented
   failure is cluttered field photos. Brightness, contrast, translation
   and heavier zoom push the model away from expecting a clean plain
   background. This will not close the domain gap — only real field
   photos do that — but it narrows it.

3. HONEST PER-CLASS REPORTING. 38 classes are not balanced. Overall
   accuracy hides the rare ones, so macro F1 and the worst-performing
   classes are reported too.

4. A METRICS FILE the app reads, so the interface never shows a number
   that was typed in by hand.

Preprocessing stays as rescale 1/255 to match what the API already does.
If you change it here, change it in backend/app/services/disease_service.py.
"""

import json
import os

import numpy as np
import tensorflow as tf
from sklearn.metrics import classification_report, f1_score
from tensorflow.keras import layers, models, optimizers

DATA_DIR = "/content/plantvillage/color"   # adjust to your Colab path
OUT_DIR = "/content/out"
IMG_SIZE = (224, 224)
BATCH = 32
EPOCHS_HEAD = 8
EPOCHS_FINETUNE = 6
UNFREEZE_FROM = 100   # MobileNetV2 has 154 layers; unfreeze the top ~54


def build_datasets():
    train = tf.keras.utils.image_dataset_from_directory(
        DATA_DIR, validation_split=0.2, subset="training", seed=42,
        image_size=IMG_SIZE, batch_size=BATCH,
    )
    val = tf.keras.utils.image_dataset_from_directory(
        DATA_DIR, validation_split=0.2, subset="validation", seed=42,
        image_size=IMG_SIZE, batch_size=BATCH,
    )
    class_names = train.class_names

    augment = tf.keras.Sequential([
        layers.RandomFlip("horizontal_and_vertical"),
        layers.RandomRotation(0.25),
        layers.RandomZoom(0.25),
        layers.RandomTranslation(0.15, 0.15),
        layers.RandomBrightness(0.25, value_range=(0.0, 255.0)),
        layers.RandomContrast(0.25),
    ], name="augment")

    rescale = layers.Rescaling(1.0 / 255)
    auto = tf.data.AUTOTUNE

    train = (train
             .map(lambda x, y: (rescale(augment(x, training=True)), y), num_parallel_calls=auto)
             .prefetch(auto))
    val_eval = val.map(lambda x, y: (rescale(x), y), num_parallel_calls=auto).prefetch(auto)
    return train, val_eval, class_names


def build_model(n_classes):
    base = tf.keras.applications.MobileNetV2(
        input_shape=(*IMG_SIZE, 3), include_top=False, weights="imagenet"
    )
    base.trainable = False
    model = models.Sequential([
        base,
        layers.GlobalAveragePooling2D(),
        layers.Dropout(0.3),
        layers.Dense(256, activation="relu"),
        layers.Dropout(0.3),
        layers.Dense(n_classes, activation="softmax"),
    ])
    return model, base


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    train, val, class_names = build_datasets()
    print(f"{len(class_names)} classes")

    model, base = build_model(len(class_names))

    # ---- phase 1: train the head only ----
    print("\nPHASE 1 — training the new head, base frozen")
    model.compile(optimizer=optimizers.Adam(1e-3),
                  loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=EPOCHS_HEAD,
              callbacks=[tf.keras.callbacks.EarlyStopping(
                  patience=3, restore_best_weights=True, monitor="val_accuracy")])

    # ---- phase 2: unfreeze the top of the base ----
    print("\nPHASE 2 — fine-tuning the top of MobileNetV2 at a low learning rate")
    base.trainable = True
    for layer in base.layers[:UNFREEZE_FROM]:
        layer.trainable = False
    # BatchNorm layers stay in inference mode — unfreezing them on a small
    # dataset destabilises training badly.
    for layer in base.layers:
        if isinstance(layer, layers.BatchNormalization):
            layer.trainable = False

    model.compile(optimizer=optimizers.Adam(1e-5),
                  loss="sparse_categorical_crossentropy", metrics=["accuracy"])
    model.fit(train, validation_data=val, epochs=EPOCHS_FINETUNE,
              callbacks=[tf.keras.callbacks.EarlyStopping(
                  patience=3, restore_best_weights=True, monitor="val_accuracy")])

    # ---- evaluation ----
    print("\nEVALUATION")
    y_true, y_pred = [], []
    for images, labels in val:
        probs = model.predict(images, verbose=0)
        y_true.extend(labels.numpy())
        y_pred.extend(np.argmax(probs, axis=1))
    y_true, y_pred = np.array(y_true), np.array(y_pred)

    accuracy = float((y_true == y_pred).mean())
    macro_f1 = float(f1_score(y_true, y_pred, average="macro"))
    print(f"Accuracy: {accuracy * 100:.2f}%   Macro F1: {macro_f1:.4f}")
    print(classification_report(y_true, y_pred, target_names=class_names, zero_division=0))

    per_class = f1_score(y_true, y_pred, average=None, zero_division=0)
    worst = sorted(zip(class_names, per_class), key=lambda t: t[1])[:5]
    print("Weakest classes:")
    for name, score in worst:
        print(f"  {name:45s} F1 {score:.3f}")

    # ---- save ----
    model.save(os.path.join(OUT_DIR, "disease_model.h5"))
    with open(os.path.join(OUT_DIR, "class_names.json"), "w") as f:
        json.dump(class_names, f)
    with open(os.path.join(OUT_DIR, "metrics.json"), "w") as f:
        json.dump({
            "module": "disease_detection",
            "model": "MobileNetV2 (transfer learning, two-phase fine-tuning)",
            "rows": int(len(y_true)),
            "classes": len(class_names),
            "unit": "accuracy",
            "protocol": {
                "name": "Held-out validation split",
                "detail": "20% of PlantVillage held out, evaluated after fine-tuning.",
                "why": "Macro F1 is reported alongside accuracy because the 38 classes are not balanced.",
            },
            "metrics": {"accuracy": round(accuracy, 4), "macro_f1": round(macro_f1, 4)},
            "weakest_classes": [
                {"class": n, "f1": round(float(s), 3)} for n, s in worst
            ],
            "caveat": (
                "PlantVillage images are single leaves on plain backgrounds. This score "
                "describes that setting. Accuracy on cluttered field photographs is lower "
                "and is a property of the training data, not a defect in the model."
            ),
        }, f, indent=2)

    print(f"\nSaved to {OUT_DIR}. Download all three files into models/disease/.")


if __name__ == "__main__":
    main()
