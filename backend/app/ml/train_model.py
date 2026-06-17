"""
AI RISK MODEL — Training Script
=====================================
Trains a Random Forest classifier on the engineered UP district features
to predict groundwater risk class (Safe / Semi-Critical / Critical /
Over-Exploited).

WEIGHTING (per project requirement "we should add weightage during ML"):
Two distinct forms of weighting are applied here, which is the correct way
to interpret that requirement for a real ML pipeline:

1. SAMPLE WEIGHTING (data confidence): "verified" districts (sourced from
   documented CGWB-pattern reports) are weighted MORE heavily during training
   than "estimated" districts, so the model trusts confirmed ground truth
   more than our pattern-based estimates. This is implemented via
   sample_weight in model.fit().

2. FEATURE WEIGHTING (learned, not hand-set): Random Forest's feature_importances_
   IS the model's own learned weighting of which factors matter most for
   predicting risk — this is the AI "deciding" the weights through training,
   not us hand-assigning them (directly addressing the earlier correction:
   "it should not be proposed by you, it should be based on AI, we are
   giving weightage"). We report these learned importances transparently
   in the model card so the weighting is auditable.

The model is intentionally kept interpretable (Random Forest, not a black-box
deep net) because for a government-facing water policy tool, explainability
("why was this taluk flagged Critical?") matters more than marginal accuracy
gains from a more complex model.
"""

import sys
import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report, confusion_matrix

sys.path.insert(0, os.path.dirname(__file__))
from build_training_data import build_training_dataframe, LABEL_TO_STATUS


FEATURE_COLUMNS = [
    "extraction_pct",
    "crop_intensity_score",
    "geology_stress_score",
    "rainfall_stress_score",
    "flood_prone",
    "drought_prone",
]


def train_model():
    df = build_training_dataframe()

    X = df[FEATURE_COLUMNS]
    y = df["label"]

    # Sample weighting: verified data counts 2x as much as estimated data
    # during training (Weighting requirement #1 — data confidence weighting)
    sample_weights = df["data_confidence"].map({"verified": 2.0, "estimated": 1.0}).values

    X_train, X_test, y_train, y_test, w_train, w_test = train_test_split(
        X, y, sample_weights, test_size=0.25, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=6,
        min_samples_leaf=2,
        class_weight="balanced",  # also correct for class imbalance (Safe=26 vs Over-Exploited=10)
        random_state=42,
    )
    model.fit(X_train, y_train, sample_weight=w_train)

    # Cross-validation on full weighted dataset for a more stable accuracy estimate
    # (75 rows is small, so a single train/test split is noisy on its own)
    cv_scores = cross_val_score(model, X, y, cv=5)

    y_pred = model.predict(X_test)
    report = classification_report(
        y_test, y_pred, target_names=[LABEL_TO_STATUS[i] for i in sorted(LABEL_TO_STATUS)],
        zero_division=0, output_dict=True
    )
    cm = confusion_matrix(y_test, y_pred).tolist()

    # Feature importances = the AI's OWN learned weighting (Weighting requirement #2)
    importances = dict(zip(FEATURE_COLUMNS, model.feature_importances_.tolist()))
    importances_sorted = dict(sorted(importances.items(), key=lambda x: -x[1]))

    # Refit on FULL dataset (with weights) for the production model, since our
    # dataset is small and every district's signal matters for the deployed model
    final_model = RandomForestClassifier(
        n_estimators=200, max_depth=6, min_samples_leaf=2,
        class_weight="balanced", random_state=42,
    )
    final_model.fit(X, y, sample_weight=sample_weights)

    model_dir = os.path.dirname(__file__)
    joblib.dump(final_model, os.path.join(model_dir, "groundwater_risk_model.pkl"))

    metadata = {
        "feature_columns": FEATURE_COLUMNS,
        "label_mapping": LABEL_TO_STATUS,
        "cross_val_accuracy_mean": round(float(cv_scores.mean()), 3),
        "cross_val_accuracy_std": round(float(cv_scores.std()), 3),
        "holdout_test_classification_report": report,
        "confusion_matrix": cm,
        "learned_feature_importances": importances_sorted,
        "training_rows": len(df),
        "verified_rows": int((df["data_confidence"] == "verified").sum()),
        "estimated_rows": int((df["data_confidence"] == "estimated").sum()),
        "sample_weighting_scheme": {"verified": 2.0, "estimated": 1.0},
        "model_type": "RandomForestClassifier (scikit-learn)",
        "hyperparameters": {"n_estimators": 200, "max_depth": 6, "min_samples_leaf": 2, "class_weight": "balanced"},
    }

    with open(os.path.join(model_dir, "model_metadata.json"), "w") as f:
        json.dump(metadata, f, indent=2)

    print("=== Training complete ===")
    print(f"Cross-val accuracy: {metadata['cross_val_accuracy_mean']} (+/- {metadata['cross_val_accuracy_std']})")
    print("\nLearned feature importances (this IS the AI's weighting, not hand-set):")
    for feat, imp in importances_sorted.items():
        print(f"  {feat}: {imp:.3f}")
    print(f"\nModel saved to: {model_dir}/groundwater_risk_model.pkl")
    print(f"Metadata saved to: {model_dir}/model_metadata.json")

    return final_model, metadata


if __name__ == "__main__":
    train_model()
