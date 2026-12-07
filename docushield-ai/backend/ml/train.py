"""Train the TF-IDF + multinomial Logistic Regression model.

Usage:  python -m ml.train   (from the backend directory)
"""
import json
import os
from datetime import datetime, timezone

import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from ml.features import build_vectorizer
from ml.preprocessing import preprocess

LABELS = ["Low", "Medium", "High"]
MODEL_FILE = "risk_model.joblib"
METRICS_FILE = "metrics.json"


def build_pipeline():
    return Pipeline([
        ("tfidf", build_vectorizer()),
        ("clf", LogisticRegression(max_iter=2000, C=4.0, class_weight="balanced")),
    ])


def train(dataset_path, model_dir, seed=42):
    df = pd.read_csv(dataset_path).dropna(subset=["text", "risk_label"])
    df = df[df["risk_label"].isin(LABELS)]
    X = df["text"].astype(str).map(preprocess).values
    y = df["risk_label"].values

    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, stratify=y, random_state=seed)
    eval_pipe = build_pipeline().fit(X_tr, y_tr)
    pred = eval_pipe.predict(X_te)
    report = classification_report(y_te, pred, labels=LABELS, output_dict=True, zero_division=0)

    # Final model is fitted on the full dataset.
    pipe = build_pipeline().fit(X, y)

    version = datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    metrics = {
        "model_version": version,
        "algorithm": "TF-IDF (1-2 grams) + multinomial Logistic Regression",
        "trained_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "dataset": os.path.basename(dataset_path),
        "n_samples": int(len(df)),
        "class_counts": {k: int(v) for k, v in df["risk_label"].value_counts().items()},
        "n_features": int(len(pipe.named_steps["tfidf"].vocabulary_)),
        "holdout": {
            "test_size": int(len(y_te)),
            "accuracy": round(float(accuracy_score(y_te, pred)), 4),
            "per_class": {
                k: {m: round(float(report[k][m]), 4) for m in ("precision", "recall", "f1-score")}
                for k in LABELS
            },
            "confusion_matrix": {
                "labels": LABELS,
                "matrix": confusion_matrix(y_te, pred, labels=LABELS).tolist(),
            },
        },
        "notes": [
            "Trained on a small synthetic, template-based dataset; metrics are optimistic.",
            "Confidence is the uncalibrated maximum class probability.",
        ],
    }
    os.makedirs(model_dir, exist_ok=True)
    joblib.dump({"pipeline": pipe, "labels": list(pipe.classes_), "version": version},
                os.path.join(model_dir, MODEL_FILE))
    with open(os.path.join(model_dir, METRICS_FILE), "w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2)
    return metrics


if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import Config

    m = train(Config.DATASET_PATH, Config.MODEL_DIR)
    print(json.dumps({k: m[k] for k in ("model_version", "n_samples", "holdout")}, indent=2))
