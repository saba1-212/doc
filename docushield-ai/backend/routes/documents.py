from flask import Blueprint, jsonify, request

from errors import ValidationError
from models import document_model as repo
from routes.validators import parse_choice, parse_date, parse_int
from services import document_service

bp = Blueprint("documents", __name__, url_prefix="/api/documents")


@bp.post("/upload")
def upload():
    doc = document_service.upload_document(
        request.files.get("file"), uploaded_by=request.form.get("uploaded_by")
    )
    return jsonify({"document": doc, "message": "Document uploaded and text extracted."}), 201


@bp.post("/analyze")
def analyze():
    body = request.get_json(silent=True) or {}
    doc_id = parse_int(body.get("document_id"), "document_id", minimum=1)
    result = document_service.analyze_document(doc_id)
    return jsonify({"analysis": result})


@bp.get("")
def list_documents():
    a = request.args
    page = parse_int(a.get("page"), "page", default=1, minimum=1)
    page_size = parse_int(a.get("page_size"), "page_size", default=20, minimum=1, maximum=100)
    search = (a.get("search") or "").strip()[:200] or None
    risk = parse_choice(a.get("risk"), "risk", ("Low", "Medium", "High"))
    status = parse_choice(a.get("review_status"), "review_status",
                          ("pending", "reviewed", "not_required", "unanalyzed"))
    date_from = parse_date(a.get("date_from"), "date_from")
    date_to = parse_date(a.get("date_to"), "date_to")
    if date_from and date_to and date_from > date_to:
        raise ValidationError("'date_from' must not be after 'date_to'.")
    sort = parse_choice(a.get("sort"), "sort", tuple(repo.SORTABLE), default="created_at")
    order = parse_choice(a.get("order"), "order", ("asc", "desc"), default="desc")
    items, total = repo.list_documents(search, risk, status, date_from, date_to,
                                       sort, order, page, page_size)
    return jsonify({
        "items": items, "total": total, "page": page, "page_size": page_size,
        "pages": (total + page_size - 1) // page_size,
    })


@bp.get("/<int:doc_id>")
def detail(doc_id):
    return jsonify({"document": document_service.get_document_detail(doc_id)})


@bp.delete("/<int:doc_id>")
def delete(doc_id):
    document_service.delete_document(doc_id)
    return jsonify({"deleted": True, "id": doc_id})
