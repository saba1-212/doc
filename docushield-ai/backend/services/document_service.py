"""Upload validation and analysis orchestration."""
import os
import re
import tempfile
import unicodedata
import uuid
import zipfile

from flask import current_app

from errors import InsufficientTextError, NotFoundError, ValidationError
from ml.explain import explain
from ml.extraction import extract_text
from ml.policy_rules import find_sensitive_data, run_policy_rules
from ml.predict import get_model
from ml.similarity import find_similar
from models import document_model as repo
from services.settings_service import get_threshold

RISK_LEVELS = ("Low", "Medium", "High")


# ------------------------------------------------------------- validation
def sanitize_filename(name):
    name = unicodedata.normalize("NFKC", name or "")
    name = os.path.basename(name.replace("\\", "/"))
    name = re.sub(r"[^\w.\- ()]", "_", name).strip(" .")
    return (name or "document")[:150]


def _extension(name):
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def _check_signature(path, ext):
    with open(path, "rb") as fh:
        head = fh.read(8192)
    if ext == "pdf":
        if b"%PDF-" not in head[:1024]:
            raise ValidationError("File content is not a valid PDF.", code="invalid_signature")
    elif ext == "docx":
        if not head.startswith(b"PK\x03\x04") or not zipfile.is_zipfile(path):
            raise ValidationError("File content is not a valid DOCX document.", code="invalid_signature")
        with zipfile.ZipFile(path) as zf:
            if "word/document.xml" not in zf.namelist():
                raise ValidationError("DOCX archive is missing word/document.xml.", code="invalid_signature")
    elif ext == "txt":
        with open(path, "rb") as fh:
            if b"\x00" in fh.read():
                raise ValidationError("Text file contains binary data.", code="invalid_signature")


def validate_upload(file_storage, cfg):
    if file_storage is None or not file_storage.filename:
        raise ValidationError("No file was provided.", code="no_file")
    display_name = sanitize_filename(file_storage.filename)
    ext = _extension(display_name)
    if ext not in cfg["ALLOWED_EXTENSIONS"]:
        raise ValidationError(
            "Unsupported file type. Please upload a PDF, DOCX or TXT file.", code="unsupported_type"
        )
    mime = (file_storage.mimetype or "").lower()
    if mime and mime not in cfg["ALLOWED_MIME_TYPES"][ext]:
        raise ValidationError(
            f"MIME type '{mime}' does not match the .{ext} extension.", code="mime_mismatch"
        )
    return display_name, ext


# ------------------------------------------------------------- upload
def upload_document(file_storage, uploaded_by=None):
    cfg = current_app.config
    display_name, ext = validate_upload(file_storage, cfg)

    fd, tmp_path = tempfile.mkstemp(prefix="ds_", suffix="." + ext)
    try:
        size = 0
        with os.fdopen(fd, "wb") as out:
            while True:
                chunk = file_storage.stream.read(64 * 1024)
                if not chunk:
                    break
                size += len(chunk)
                if size > cfg["MAX_UPLOAD_BYTES"]:
                    raise ValidationError(
                        f"File exceeds the {cfg['MAX_UPLOAD_BYTES'] // (1024 * 1024)} MB limit.",
                        code="file_too_large",
                    )
                out.write(chunk)
        if size == 0:
            raise InsufficientTextError("The uploaded file is empty.", code="empty_file")

        _check_signature(tmp_path, ext)
        try:
            text, pages = extract_text(tmp_path, ext)
        except Exception:
            current_app.logger.warning("Extraction failed for a .%s upload", ext)
            raise ValidationError("Could not read the document. It may be corrupted or encrypted.",
                                  code="extraction_failed")

        words = len(text.split())
        if len(text) < cfg["MIN_TEXT_CHARS"] or words < cfg["MIN_TEXT_WORDS"]:
            if ext == "pdf" and len(text.strip()) == 0:
                msg = ("No readable text was found. This looks like a scanned/image-only PDF; "
                       "OCR is not supported in this release.")
            else:
                msg = (f"Not enough readable text to analyse (need at least "
                       f"{cfg['MIN_TEXT_CHARS']} characters and {cfg['MIN_TEXT_WORDS']} words).")
            raise InsufficientTextError(msg)

        stored_name = f"{uuid.uuid4().hex}.{ext}"
        os.makedirs(cfg["UPLOAD_DIR"], exist_ok=True)
        os.replace(tmp_path, os.path.join(cfg["UPLOAD_DIR"], stored_name))
        tmp_path = None

        doc_id = repo.insert_document({
            "original_name": display_name,
            "stored_name": stored_name,
            "file_type": ext,
            "file_size": size,
            "extracted_text": text,
            "char_count": len(text),
            "word_count": words,
            "page_count": pages,
            "uploaded_by": (uploaded_by or "")[:80] or None,
        })
        return {
            "id": doc_id,
            "original_name": display_name,
            "file_type": ext,
            "file_size": size,
            "char_count": len(text),
            "word_count": words,
            "page_count": pages,
            "preview": text[:1500],
        }
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)


# ------------------------------------------------------------- analysis
def routing_decision(predicted_risk, confidence, threshold):
    reasons = []
    if predicted_risk == "High":
        reasons.append("High risk rule")
    if confidence < threshold:
        reasons.append("Low confidence")
    return bool(reasons), (", ".join(reasons) or None)


RECOMMENDATIONS = {
    "High": "Send this document for manual compliance review before relying on it.",
    "Medium": "Check the highlighted clauses and policy alerts before approval.",
    "Low": "No major concerns detected by the model. Spot-check as usual.",
}


def analyze_document(doc_id):
    doc = repo.get_document(doc_id)
    if not doc:
        raise NotFoundError("Document not found.")
    model = get_model()
    text = doc["extracted_text"]

    pred = model.predict(text)
    explanation = explain(model, pred["vector"], pred["predicted_risk"])
    alerts = run_policy_rules(text)
    sensitive = find_sensitive_data(text)
    similar = find_similar(
        model, pred["vector"], repo.analyzed_texts(exclude_id=doc_id),
        top_k=current_app.config["SIMILARITY_TOP_K"],
        min_score=current_app.config["SIMILARITY_MIN_SCORE"],
    )
    threshold = get_threshold()
    needs_review, reason = routing_decision(pred["predicted_risk"], pred["confidence"], threshold)

    analysis = {
        "predicted_risk": pred["predicted_risk"],
        "confidence": pred["confidence"],
        "probabilities": pred["probabilities"],
        "explanation": explanation,
        "policy_alerts": alerts,
        "sensitive_data": sensitive,
        "similar_documents": similar,
        "threshold_used": threshold,
        "review_required": needs_review,
        "review_reason": reason,
        "review_status": "pending" if needs_review else "not_required",
        "model_version": model.version,
    }
    repo.save_analysis(doc_id, analysis)
    return get_document_detail(doc_id)


def get_document_detail(doc_id):
    d = repo.get_document_detail(doc_id)
    if not d:
        raise NotFoundError("Document not found.")
    text = d.pop("extracted_text")
    d["preview"] = text[:3000]
    d["text_truncated"] = len(text) > 3000
    d.pop("stored_name", None)
    if d.get("predicted_risk"):
        d["recommendation"] = RECOMMENDATIONS[d["predicted_risk"]]
        d["review_required"] = bool(d["review_required"])
    return d


def delete_document(doc_id):
    doc = repo.get_document(doc_id)
    if not doc:
        raise NotFoundError("Document not found.")
    repo.delete_document(doc_id)
    path = os.path.join(current_app.config["UPLOAD_DIR"], doc["stored_name"])
    if os.path.exists(path):
        os.remove(path)
