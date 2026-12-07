"""Central configuration for the DocuShield AI backend.

Every value can be overridden through an environment variable so that tests
and deployments can point the app at different storage locations.
"""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


class Config:
    BASE_DIR = BASE_DIR
    STORAGE_DIR = os.environ.get("DOCUSHIELD_STORAGE", os.path.join(BASE_DIR, "storage"))
    DATABASE_PATH = os.environ.get("DOCUSHIELD_DB", os.path.join(STORAGE_DIR, "docushield.db"))
    UPLOAD_DIR = os.environ.get("DOCUSHIELD_UPLOADS", os.path.join(STORAGE_DIR, "uploads"))
    MODEL_DIR = os.environ.get("DOCUSHIELD_MODEL_DIR", os.path.join(BASE_DIR, "ml", "artifacts"))
    DATASET_PATH = os.environ.get(
        "DOCUSHIELD_DATASET", os.path.join(BASE_DIR, "datasets", "sample_documents.csv")
    )
    FRONTEND_DIST = os.environ.get(
        "DOCUSHIELD_FRONTEND_DIST", os.path.join(BASE_DIR, "..", "frontend", "dist")
    )

    # Upload limits (README: 10 MB)
    MAX_UPLOAD_BYTES = int(os.environ.get("DOCUSHIELD_MAX_UPLOAD_BYTES", 10 * 1024 * 1024))
    MAX_CONTENT_LENGTH = MAX_UPLOAD_BYTES + 64 * 1024  # small allowance for multipart overhead
    ALLOWED_EXTENSIONS = {"pdf", "docx", "txt"}
    ALLOWED_MIME_TYPES = {
        "pdf": {"application/pdf", "application/x-pdf"},
        "docx": {
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "application/zip",
            "application/octet-stream",
        },
        "txt": {"text/plain", "application/octet-stream"},
    }

    # Minimum content requirements before analysis
    MIN_TEXT_CHARS = int(os.environ.get("DOCUSHIELD_MIN_CHARS", 50))
    MIN_TEXT_WORDS = int(os.environ.get("DOCUSHIELD_MIN_WORDS", 10))

    # Review routing
    DEFAULT_CONFIDENCE_THRESHOLD = 0.80
    MIN_THRESHOLD = 0.50
    MAX_THRESHOLD = 0.99

    SIMILARITY_TOP_K = 3
    SIMILARITY_MIN_SCORE = 0.10
