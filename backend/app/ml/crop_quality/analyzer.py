"""Modular image-based crop quality visual assessment pipeline.

Transparency notice:
- If QUALITY_MODEL_PATH points to a valid pretrained/custom PyTorch or ONNX model,
  you can plug inference into `_run_custom_model()`.
- When no verified weights are configured (default hackathon setup), this module
  performs real Pillow + NumPy visual feature analysis (color ripeness spectrum,
  dark-spot/blemish proxy ratio, color uniformity, and Laplacian-style sharpness)
  and explicitly labels the output as heuristic demonstration mode.
"""

from pathlib import Path
from typing import Any, Dict, List

import numpy as np
from PIL import Image, ImageFilter

from app.core.config import settings

SUPPORTED_CROPS = ["Tomato", "Potato", "Apple", "Banana", "Mango"]

# Rough target hue windows (OpenCV-scaled 0-360° converted from Pillow HSV 0-255)
CROP_PROFILES: Dict[str, Dict[str, Any]] = {
    "Tomato": {"desc": "red-orange ripe surface", "ripe_h_ranges": [(0, 28), (330, 360)], "min_sat": 0.30},
    "Potato": {"desc": "golden-brown dry skin", "ripe_h_ranges": [(20, 55)], "min_sat": 0.14},
    "Apple": {"desc": "crimson-red or crisp green skin", "ripe_h_ranges": [(0, 32), (325, 360), (65, 130)], "min_sat": 0.25},
    "Banana": {"desc": "bright yellow ripe peel", "ripe_h_ranges": [(38, 68)], "min_sat": 0.28},
    "Mango": {"desc": "saffron-yellow/orange blush", "ripe_h_ranges": [(18, 65)], "min_sat": 0.28},
}

DISCLAIMER = (
    "This is an AI-assisted visual assessment for demonstration and decision-support purposes only — "
    "not an official agricultural grading certificate. It cannot detect invisible internal damage, "
    "pesticide residue, moisture core, or pathogen contamination from a standard photograph."
)


def _compute_image_metrics(image_path: Path, crop_name: str) -> Dict[str, float]:
    with Image.open(image_path) as img:
        rgb_img = img.convert("RGB").resize((256, 256))
        arr = np.asarray(rgb_img, dtype=np.float32) / 255.0

        # Brightness & dark blemish proxy
        luma = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
        dark_spot_ratio = float(np.mean(luma < 0.22))
        overexposed_ratio = float(np.mean(luma > 0.94))
        brightness_mean = float(np.mean(luma))

        # HSV statistics
        hsv = np.asarray(rgb_img.convert("HSV"), dtype=np.float32)
        h_deg = (hsv[:, :, 0] / 255.0) * 360.0
        s = hsv[:, :, 1] / 255.0
        v = hsv[:, :, 2] / 255.0

        # Foreground heuristic (exclude pure white/black studio background pixels)
        fg_mask = (v > 0.12) & ~((s < 0.08) & (v > 0.88))
        if int(np.sum(fg_mask)) < 200:
            fg_mask = np.ones_like(v, dtype=bool)

        fg_h = h_deg[fg_mask]
        fg_s = s[fg_mask]
        fg_luma = luma[fg_mask]

        # Color match against crop ripe hue spectrum
        profile = CROP_PROFILES.get(crop_name, CROP_PROFILES["Tomato"])
        ripe_mask = np.zeros_like(fg_h, dtype=bool)
        for lo, hi in profile["ripe_h_ranges"]:
            ripe_mask |= (fg_h >= lo) & (fg_h <= hi)
        ripe_mask &= fg_s >= profile["min_sat"]
        color_match_ratio = float(np.mean(ripe_mask))

        # Uniformity & saturation
        sat_mean = float(np.mean(fg_s))
        luma_std = float(np.std(fg_luma))
        color_uniformity = float(np.clip(1.0 - (luma_std * 1.9), 0.1, 0.98))

        # Texture/sharpness proxy via edge filter variance
        gray_edges = rgb_img.convert("L").filter(ImageFilter.FIND_EDGES)
        edge_var = float(np.var(np.asarray(gray_edges, dtype=np.float32) / 255.0))
        sharpness_score = float(np.clip(edge_var * 18.0, 0.05, 1.0))

        # Foreground dark-spot ratio (potential bruising / shadow proxy)
        fg_dark_ratio = float(np.mean(fg_luma < 0.24))

    return {
        "color_match_pct": round(color_match_ratio * 100, 1),
        "dark_spot_pct": round(fg_dark_ratio * 100, 1),
        "uniformity_pct": round(color_uniformity * 100, 1),
        "saturation_pct": round(sat_mean * 100, 1),
        "sharpness_score": round(sharpness_score * 100, 1),
        "brightness_pct": round(brightness_mean * 100, 1),
        "overexposed_pct": round(overexposed_ratio * 100, 1),
        "global_dark_pct": round(dark_spot_ratio * 100, 1),
    }


def analyze_crop_image(image_path: Path, crop_name: str) -> Dict[str, Any]:
    """Run visual crop quality assessment and return honest observations & next steps."""
    canonical_crop = next(
        (c for c in SUPPORTED_CROPS if c.lower() == crop_name.strip().lower()),
        crop_name.strip().title() or "Tomato",
    )

    model_mode = "DEMO MODE (Heuristic Visual Feature Analysis)"
    if settings.QUALITY_MODEL_PATH and Path(settings.QUALITY_MODEL_PATH).exists():
        # Hook for user-supplied trained neural weights
        model_mode = "CUSTOM WEIGHTS CONFIGURED (Fallback Heuristic Active)"

    metrics = _compute_image_metrics(image_path, canonical_crop)

    # Composite visual heuristic score (0-100)
    score = (
        0.34 * metrics["color_match_pct"]
        + 0.28 * metrics["uniformity_pct"]
        + 0.16 * metrics["sharpness_score"]
        + 0.22 * max(0.0, 100.0 - metrics["dark_spot_pct"] * 2.4)
    )
    score = float(np.clip(score, 15.0, 96.0))

    # Map to visual tier and honest confidence estimate
    observations: List[str] = []
    next_steps: List[str] = []

    if metrics["sharpness_score"] < 28:
        observations.append("Image appears slightly soft or low-contrast; surface defects may be obscured.")
    else:
        observations.append(f"Image sharpness looks adequate ({metrics['sharpness_score']:.0f}/100) for surface inspection.")

    if metrics["color_match_pct"] >= 50:
        observations.append(
            f"Surface color aligns well ({metrics['color_match_pct']:.0f}%) with expected {canonical_crop.lower()} ripeness tones."
        )
    elif metrics["color_match_pct"] >= 22:
        observations.append(
            f"Moderate color alignment ({metrics['color_match_pct']:.0f}%) with typical ripe {canonical_crop.lower()} hues — mixed ripeness or lighting shift possible."
        )
    else:
        observations.append(
            f"Low color match ({metrics['color_match_pct']:.0f}%) for typical ripe {canonical_crop.lower()} tones — verify crop selection, unripe state, or camera lighting."
        )

    if metrics["dark_spot_pct"] >= 22:
        observations.append(
            f"Elevated dark-region coverage ({metrics['dark_spot_pct']:.1f}%) detected — inspect physically for bruising, rot, or heavy shadows."
        )
    elif metrics["dark_spot_pct"] >= 10:
        observations.append(
            f"Minor dark patches ({metrics['dark_spot_pct']:.1f}%) detected — spot-check surface blemishes before packing."
        )
    else:
        observations.append(
            f"Minimal dark blemishes ({metrics['dark_spot_pct']:.1f}%) visible under current lighting."
        )

    if score >= 68 and metrics["dark_spot_pct"] < 14:
        grade = "Visual Grade A (Good Appearance)"
        confidence = min(0.76, round(0.52 + (score - 68) * 0.008, 2))
        next_steps = [
            "Suitable for primary APMC mandi dispatch; use ventilated crates to protect appearance.",
            "Keep separate from bruised or overripe lots during transport.",
            "Confirm physical firmness and weight grading manually before pricing.",
        ]
    elif score >= 46:
        grade = "Visual Grade B (Fair / Mixed Lot)"
        confidence = min(0.71, round(0.48 + abs(score - 57) * 0.006, 2))
        next_steps = [
            "Sort out visibly discolored or soft pieces to protect average lot price.",
            "Prioritize nearby markets to shorten transit stress.",
            "Run a Spoilage Risk check using your current storage temperature and humidity.",
        ]
    else:
        grade = "Needs Manual Inspection (Lower Visual Score)"
        confidence = 0.44
        next_steps = [
            "Retake photo in even daylight against a plain background to rule out shadow artifacts.",
            "Physically inspect the lot for cuts, bruising, fungal spots, or heat damage.",
            "Consider faster local sale or processing channels if deterioration is confirmed.",
        ]

    if metrics["overexposed_pct"] > 12:
        observations.append("Highlights appear slightly overexposed, which can wash out skin color signals.")

    return {
        "crop_name": canonical_crop,
        "quality_grade": grade,
        "confidence_score": round(confidence, 2),
        "observations": observations,
        "next_steps": next_steps,
        "metrics_json": {
            **metrics,
            "composite_visual_score": round(score, 1),
            "weights_note": "Heuristic RGB/HSV/edge pipeline active (no trained neural checkpoint loaded).",
        },
        "model_mode": model_mode,
        "disclaimer": DISCLAIMER,
    }
