from flask import Blueprint, jsonify, request

from models import document_model as repo
from services import document_service, review_service

bp = Blueprint("reviews", __name__, url_prefix="/api/reviews")


@bp.get("")
def queue():
    return jsonify({"pending": repo.pending_reviews(), "recent": repo.recent_reviews()})


@bp.post("/<int:doc_id>")
def decide(doc_id):
    body = request.get_json(silent=True) or {}
    review_service.save_decision(
        doc_id, body.get("final_risk"), body.get("comment"), body.get("reviewer_name")
    )
    return jsonify({"document": document_service.get_document_detail(doc_id),
                    "message": "Review decision saved."})
