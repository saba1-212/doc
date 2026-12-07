"""Cosine-similarity search over TF-IDF vectors of previously analysed documents."""
from sklearn.metrics.pairwise import cosine_similarity


def find_similar(model, query_vector, candidates, top_k=3, min_score=0.1):
    if not candidates:
        return []
    texts = [c["extracted_text"] for c in candidates]
    from ml.preprocessing import preprocess

    matrix = model.vectorizer.transform([preprocess(t) for t in texts])
    scores = cosine_similarity(query_vector, matrix)[0]
    ranked = sorted(zip(candidates, scores), key=lambda x: -x[1])
    return [
        {"id": c["id"], "name": c["original_name"], "risk": c["risk"], "similarity": round(float(s), 4)}
        for c, s in ranked[:top_k] if s >= min_score
    ]
