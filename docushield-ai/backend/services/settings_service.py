from flask import current_app

from errors import ValidationError
from models import document_model as repo


def get_threshold():
    raw = repo.get_setting("confidence_threshold")
    try:
        return float(raw)
    except (TypeError, ValueError):
        return current_app.config["DEFAULT_CONFIDENCE_THRESHOLD"]


def set_threshold(value):
    cfg = current_app.config
    try:
        value = float(value)
    except (TypeError, ValueError):
        raise ValidationError("confidence_threshold must be a number.", code="invalid_threshold")
    if not (cfg["MIN_THRESHOLD"] <= value <= cfg["MAX_THRESHOLD"]):
        raise ValidationError(
            f"confidence_threshold must be between {cfg['MIN_THRESHOLD']} and {cfg['MAX_THRESHOLD']}.",
            code="invalid_threshold",
        )
    repo.set_setting("confidence_threshold", round(value, 4))
    return round(value, 4)
