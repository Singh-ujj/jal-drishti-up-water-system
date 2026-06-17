"""
AI RISK MODEL — Training Data Construction
================================================
Builds a labeled training dataset from the UP district master dataset
(backend/app/data/up_districts.py). Each row represents one district's
known/baseline state, with engineered features matching the weighted
factor system designed during the project's research phase (see
gis_spatial.py weight tables) and a label derived from the CGWB-pattern
classification already attached to each district.

Why this is genuine ML and not a lookup table:
- The model (Random Forest) learns the NON-LINEAR relationship between
  features (extraction %, zone, rainfall proxy, crop water-intensity) and
  the CGWB status label, rather than us hand-coding "if extraction>100 then
  over-exploited". It generalizes to NEW lat/lon points that aren't in this
  table (e.g. a taluk within a district, or a point with live-fetched
  climate data that differs from the district baseline) by interpolating
  across the learned decision boundaries.
- At inference time (see risk_engine.py), the model is fed LIVE recalculated
  features (current rainfall fetched fresh, current recharge computed via
  the WTF formula) rather than the static training baseline — satisfying
  the project's "real-time, recalculated live" requirement while the
  underlying learned weights come from this historical/baseline dataset.

Honesty note: training data quality mirrors the data_confidence flags in
up_districts.py. 24 districts are "verified" (sourced from documented CGWB
reports during project research); 51 are "estimated" using consistent
regional hydrogeological logic. This is disclosed in the model card
(ml/MODEL_CARD.md) and surfaced via the model's own confidence/probability
output rather than presented as uniformly certain ground truth.
"""

import sys
import os
import pandas as pd
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))
from app.data.up_districts import UP_DISTRICTS, GeoZone, CGWBStatus


# Crop water-intensity score (0-100), used as an engineered feature.
# Higher = more water-intensive dominant crop = higher groundwater stress driver.
CROP_INTENSITY_SCORE = {
    "Sugarcane": 95, "Sugarcane/Wheat": 88, "Sugarcane/Rice": 92, "Wheat/Sugarcane": 85,
    "Rice": 80, "Rice/Wheat": 75, "Wheat/Rice": 75, "Rice/Sugarcane": 90, "Rice/Pulses": 65,
    "Wheat": 55, "Wheat/Mustard": 50, "Wheat/Pulses": 48, "Mustard/Wheat": 50,
    "Potato": 60, "Potato/Wheat": 58,
    "Pulses": 30, "Pulses/Groundnut": 32, "Groundnut": 35,
}

ZONE_GEOLOGY_SCORE = {
    # Higher = poorer natural storage capacity (hard rock vs alluvial)
    GeoZone.BUNDELKHAND: 80,
    GeoZone.GANGETIC_PLAIN: 25,
    GeoZone.WESTERN_SUGARCANE_BELT: 30,
    GeoZone.TERAI: 20,
}

STATUS_TO_LABEL = {
    CGWBStatus.SAFE: 0,
    CGWBStatus.SEMI_CRITICAL: 1,
    CGWBStatus.CRITICAL: 2,
    CGWBStatus.OVER_EXPLOITED: 3,
}
LABEL_TO_STATUS = {v: k.value for k, v in STATUS_TO_LABEL.items()}


def build_training_dataframe() -> pd.DataFrame:
    rows = []
    for d in UP_DISTRICTS:
        crop_score = CROP_INTENSITY_SCORE.get(d["dominant_crop"], 50)
        geology_score = ZONE_GEOLOGY_SCORE.get(d["zone"], 40)

        # Rainfall proxy: Terai/eastern districts get higher baseline rainfall score
        # (lower stress), western/Bundelkhand lower rainfall (higher stress).
        # This is a baseline proxy; at inference time this is REPLACED by the
        # live NASA POWER / Open-Meteo fetch for the queried point.
        if d["zone"] == GeoZone.TERAI:
            rainfall_stress = 20
        elif d["zone"] == GeoZone.BUNDELKHAND:
            rainfall_stress = 70
        elif d["zone"] == GeoZone.WESTERN_SUGARCANE_BELT:
            rainfall_stress = 60
        else:
            rainfall_stress = 45

        rows.append({
            "district": d["name"],
            "lat": d["lat"],
            "lon": d["lon"],
            "extraction_pct": d["extraction_pct"],
            "crop_intensity_score": crop_score,
            "geology_stress_score": geology_score,
            "rainfall_stress_score": rainfall_stress,
            "flood_prone": int(d["flood_prone"]),
            "drought_prone": int(d["drought_prone"]),
            "zone": d["zone"].value,
            "label": STATUS_TO_LABEL[d["cgwb_status"]],
            "status_str": d["cgwb_status"].value,
            "data_confidence": d["data_confidence"].value,
        })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    df = build_training_dataframe()
    out_path = os.path.join(os.path.dirname(__file__), "training_data.csv")
    df.to_csv(out_path, index=False)
    print(f"Training data written: {out_path}")
    print(f"Total rows: {len(df)}")
    print(df["status_str"].value_counts())
    print(df["data_confidence"].value_counts())
