from flask import Blueprint, current_app, jsonify, request

from database.db import db_ok
from errors import ValidationError
from ml.predict import get_model
from services.settings_service import get_threshold, set_threshold

bp = Blueprint("settings", __name__, url_prefix="/api")


def _settings_payload():
    cfg = current_app.config
    return {
        "confidence_threshold": get_threshold(),
        "threshold_bounds": [cfg["MIN_THRESHOLD"], cfg["MAX_THRESHOLD"]],
        "default_threshold": cfg["DEFAULT_CONFIDENCE_THRESHOLD"],
        "supported_file_types": sorted(cfg["ALLOWED_EXTENSIONS"]),
        "max_upload_mb": cfg["MAX_UPLOAD_BYTES"] / (1024 * 1024),
        "min_text_chars": cfg["MIN_TEXT_CHARS"],
        "min_text_words": cfg["MIN_TEXT_WORDS"],
    }


@bp.get("/settings")
def read_settings():
    return jsonify(_settings_payload())


@bp.put("/settings")
def update_settings():
    body = request.get_json(silent=True)
    if not isinstance(body, dict) or "confidence_threshold" not in body:
        raise ValidationError("Body must include 'confidence_threshold'.")
    set_threshold(body["confidence_threshold"])
    return jsonify({**_settings_payload(), "message": "Settings updated. Applies to future analyses."})


@bp.get("/model/info")
def model_info():
    model = get_model()
    if model is None:
        raise ValidationError("Model is not loaded.", code="model_unavailable")
    return jsonify({**model.metrics, "classes": model.classes})


@bp.get("/health")
def health():
    model = get_model()
    database = db_ok()
    ok = database and model is not None
    return jsonify({
        "status": "ok" if ok else "degraded",
        "database": "ok" if database else "error",
        "model": "loaded" if model else "missing",
        "model_version": model.version if model else None,
    }), (200 if ok else 503)
