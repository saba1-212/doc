"""Per-term explanation: TF-IDF weight x Logistic Regression coefficient."""
import numpy as np


def explain(model, X, predicted_class, top_k=8):
    idx = model.classes.index(predicted_class)
    coef = model.clf.coef_
    # Binary sklearn models have a single coefficient row; 3-class models have one per class.
    row = coef[idx] if coef.shape[0] > 1 else (coef[0] if idx == 1 else -coef[0])
    X = X.tocsr()
    cols = X.indices
    if cols.size == 0:
        return {"supporting": [], "opposing": [], "method": "tfidf_x_coefficient"}
    contrib = X.data * row[cols]
    order = np.argsort(contrib)
    supporting = [
        {"term": str(model.feature_names[cols[i]]), "weight": round(float(contrib[i]), 4)}
        for i in order[::-1][:top_k] if contrib[i] > 0
    ]
    opposing = [
        {"term": str(model.feature_names[cols[i]]), "weight": round(float(contrib[i]), 4)}
        for i in order[:top_k] if contrib[i] < 0
    ]
    return {"supporting": supporting, "opposing": opposing, "method": "tfidf_x_coefficient"}
