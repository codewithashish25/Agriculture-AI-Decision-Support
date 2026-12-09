"""
Disease detection — ported from src/disease_detection/predict.py.
Accepts raw image bytes (from the upload) instead of a file path, and
adds Grad-CAM heatmap generation for the MobileNetV2 base.
TensorFlow is imported lazily so the API still starts without it.
"""
import base64
import io
import json

import numpy as np
from PIL import Image

from app.config import model_file_ready, DISEASE_MODEL_PATH, DISEASE_CLASS_NAMES_PATH

IMG_SIZE = (224, 224)

_model = None
_class_names = None


def is_available() -> bool:
    return model_file_ready(DISEASE_MODEL_PATH) and DISEASE_CLASS_NAMES_PATH.exists()


def _load():
    global _model, _class_names
    if _model is None:
        import tensorflow as tf
        _model = tf.keras.models.load_model(DISEASE_MODEL_PATH)
    if _class_names is None:
        with open(DISEASE_CLASS_NAMES_PATH) as f:
            _class_names = json.load(f)
    return _model, _class_names


def _vegetation_fraction(img: Image.Image) -> float:
    """Share of pixels that look like plant matter, by excess green index.

    ExG = 2g - r - b on chromaticity-normalised channels is a standard
    vegetation index in remote sensing. Leaves score positive; skin scores
    negative because red dominates; grey walls and paper sit near zero.
    Normalising by total intensity first makes it robust to how bright or
    shadowed the photograph is.
    """
    a = np.asarray(img.resize((128, 128)), dtype=np.float32) / 255.0
    total = a.sum(axis=2) + 1e-6
    r, g, b = a[..., 0] / total, a[..., 1] / total, a[..., 2] / total
    exg = 2 * g - r - b
    return float((exg > 0.05).mean())


def _parse_class_name(name: str) -> tuple[str, str]:
    """'Tomato___Late_blight' -> ('Tomato', 'Late blight')."""
    if "___" in name:
        crop, cond = name.split("___", 1)
    else:
        crop, cond = name, ""
    # PlantVillage names carry stray underscores, e.g. "Common_rust_"
    return crop.replace("_", " ").strip(), cond.replace("_", " ").strip()


# Longest side of the returned overlay. The heatmap is blended onto the
# ORIGINAL photo, not the 224x224 copy fed to the network — otherwise a
# 4:3 photo would come back square and the comparison slider would show
# the heatmap misaligned against the user's own image.
OVERLAY_MAX_SIDE = 900

# --- out-of-distribution guard -------------------------------------------
# The network has 38 classes and no "none of these" option, so softmax
# forces every input into one of them. A photograph of a face scores higher
# than a genuine leaf does. Two cheap checks catch that before the result is
# presented as a diagnosis.
VEGETATION_MIN = 0.12   # fraction of pixels that look like plant matter
CONFIDENCE_MIN = 60.0   # below this the top class is not worth asserting
MARGIN_MIN = 15.0       # top class must beat the runner-up by this much


def _preprocess(image_bytes: bytes):
    original = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    # keep a display-sized copy at the original aspect ratio
    display = original.copy()
    if max(display.size) > OVERLAY_MAX_SIDE:
        display.thumbnail((OVERLAY_MAX_SIDE, OVERLAY_MAX_SIDE), Image.LANCZOS)

    # the network still gets the square 224x224 input it was trained on
    net_input = original.resize(IMG_SIZE, Image.BILINEAR)
    arr = np.asarray(net_input, dtype=np.float32) / 255.0
    return display, np.expand_dims(arr, axis=0)


def _find_last_conv_layer(model):
    """Return (base_submodel_or_None, last_4D_output_layer).
    Descends into a nested MobileNetV2 submodel if the base was added
    as a single layer of a Sequential model."""
    import tensorflow as tf
    for layer in reversed(model.layers):
        if isinstance(layer, tf.keras.Model):
            inner = _find_last_conv_layer(layer)
            if inner is not None:
                return layer, inner[1]
        out = getattr(layer, "output", None)
        if out is not None and len(out.shape) == 4:
            return None, layer
    return None


def _gradcam(model, img_array, class_index) -> np.ndarray | None:
    """Returns a (H, W) heatmap in [0, 1], or None if it can't be computed."""
    import tensorflow as tf
    try:
        found = _find_last_conv_layer(model)
        if found is None:
            return None
        base, conv_layer = found

        if base is not None:
            # Nested base model (e.g. Sequential([MobileNetV2, GAP, Dense...])):
            # get conv features AND base output from one graph so gradients flow,
            # then push base output through the head layers.
            feat_model = tf.keras.Model(base.input, [conv_layer.output, base.output])
            head_layers = model.layers[model.layers.index(base) + 1:]
            with tf.GradientTape() as tape:
                conv_out, y = feat_model(tf.convert_to_tensor(img_array), training=False)
                for layer in head_layers:
                    y = layer(y, training=False)
                loss = y[:, class_index]
        else:
            grad_model = tf.keras.Model(model.inputs, [conv_layer.output, model.output])
            with tf.GradientTape() as tape:
                conv_out, preds = grad_model(tf.convert_to_tensor(img_array), training=False)
                loss = preds[:, class_index]

        grads = tape.gradient(loss, conv_out)
        pooled = tf.reduce_mean(grads, axis=(0, 1, 2))
        heat = tf.reduce_sum(conv_out[0] * pooled, axis=-1).numpy()
        heat = np.maximum(heat, 0)
        if heat.max() > 0:
            heat /= heat.max()
        return heat
    except Exception as e:
        print(f"Grad-CAM failed: {e}")
        return None


def _overlay(pil_img: Image.Image, heat: np.ndarray, alpha: float = 0.45) -> str:
    """Blend the heatmap over the leaf photo at its own aspect ratio and
    return it as a base64 PNG data URL.

    The heatmap comes out of the conv layer as a small square grid (7x7 for
    MobileNetV2 at 224px). Stretching that square to a non-square photo is
    correct: the network saw a squashed square, so its attention map maps
    back onto the original by the same squash in reverse."""
    h = Image.fromarray(np.uint8(heat * 255)).resize(pil_img.size, Image.BILINEAR)
    h = np.asarray(h, dtype=np.float32) / 255.0
    # simple jet-like colormap: blue -> green -> red
    r = np.clip(1.5 * h - 0.5, 0, 1)
    g = 1 - np.abs(2 * h - 1)
    b = np.clip(1 - 1.5 * h, 0, 1)
    cmap = np.stack([r, g, b], axis=-1) * 255
    base = np.asarray(pil_img, dtype=np.float32)
    blended = np.uint8(base * (1 - alpha) + cmap * alpha)
    buf = io.BytesIO()
    # JPEG keeps the response small — a 900px PNG runs to several hundred KB
    # of base64, which is slow to shuttle through JSON on every prediction.
    Image.fromarray(blended).save(buf, format="JPEG", quality=88)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


def predict_disease(image_bytes: bytes, with_gradcam: bool = True) -> dict:
    model, class_names = _load()
    pil_img, arr = _preprocess(image_bytes)

    preds = model.predict(arr, verbose=0)[0]
    order = np.argsort(preds)[::-1]
    idx = int(order[0])
    name = class_names[idx]
    crop, condition = _parse_class_name(name)

    confidence = round(float(preds[idx]) * 100, 2)
    runner_up = round(float(preds[int(order[1])]) * 100, 2) if len(order) > 1 else 0.0
    margin = round(confidence - runner_up, 2)

    top_predictions = [
        {
            "disease": class_names[int(i)],
            "label": " — ".join(x for x in _parse_class_name(class_names[int(i)]) if x),
            "confidence": round(float(preds[int(i)]) * 100, 2),
        }
        for i in order[:3]
    ]

    vegetation = round(_vegetation_fraction(pil_img), 3)
    looks_like_plant = vegetation >= VEGETATION_MIN
    confident = confidence >= CONFIDENCE_MIN and margin >= MARGIN_MIN

    if not looks_like_plant:
        warning = (
            "This doesn't look like a plant. Try a photo of a single leaf "
            "filling most of the frame."
        )
    elif not confident:
        warning = (
            "The network isn't settled on this one — treat it as a suggestion "
            "and check it against the alternatives below."
        )
    else:
        warning = None

    gradcam_image = None
    if with_gradcam:
        heat = _gradcam(model, arr, idx)
        if heat is not None:
            gradcam_image = _overlay(pil_img, heat)

    return {
        "disease": name,
        "crop": crop,
        "condition": condition,
        "confidence": confidence,
        "margin": margin,
        "top_predictions": top_predictions,
        "vegetation_score": vegetation,
        "looks_like_plant": looks_like_plant,
        "reliable": looks_like_plant and confident,
        "warning": warning,
        "gradcam_image": gradcam_image,
    }
