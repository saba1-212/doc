"""Model loading and inference."""
import json
import os
import threading

import joblib
import numpy as np

from ml.preprocessing import preprocess
from ml.train import LABELS, METRICS_FILE, MODEL_FILE, train


class RiskModel:
    def __init__(self, bundle, metrics):
        self.pipeline = bundle["pipeline"]
        self.version = bundle.get("version")
        self.metrics = metrics
        self.vectorizer = self.pipeline.named_steps["tfidf"]
        self.clf = self.pipeline.named_steps["clf"]
        self.classes = list(self.clf.classes_)
        self.feature_names = np.array(self.vectorizer.get_feature_names_out())

    def vectorize(self, text):
        return self.vectorizer.transform([preprocess(text)])

    def predict(self, text):
        X = self.vectorize(text)
        proba = self.clf.predict_proba(X)[0]
        probs = {c: round(float(p), 4) for c, p in zip(self.classes, proba)}
        probs = {label: probs.get(label, 0.0) for label in LABELS}
        predicted = max(probs, key=probs.get)
        return {
            "predicted_risk": predicted,
            "confidence": probs[predicted],
            "probabilities": probs,
            "vector": X,
        }


_model = None
_lock = threading.Lock()


def ensure_model(model_dir, dataset_path, force_retrain=False):
    """Load an existing model artefact, or train one from the bundled dataset."""
    global _model
    with _lock:
        model_path = os.path.join(model_dir, MODEL_FILE)
        metrics_path = os.path.join(model_dir, METRICS_FILE)
        if force_retrain or not os.path.exists(model_path):
            train(dataset_path, model_dir)
        bundle = joblib.load(model_path)
        metrics = {}
        if os.path.exists(metrics_path):
            with open(metrics_path, encoding="utf-8") as fh:
                metrics = json.load(fh)
        _model = RiskModel(bundle, metrics)
        return _model


def get_model():
    return _model
