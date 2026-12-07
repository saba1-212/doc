"""Human review decisions. The original AI prediction is never overwritten."""
from errors import NotFoundError, ValidationError
from models import document_model as repo

RISK_LEVELS = ("Low", "Medium", "High")


def save_decision(doc_id, final_risk, comment=None, reviewer_name=None):
    detail = repo.get_document_detail(doc_id)
    if not detail:
        raise NotFoundError("Document not found.")
    if not detail.get("predicted_risk"):
        raise ValidationError("Document has not been analysed yet.", code="not_analyzed")
    if final_risk not in RISK_LEVELS:
        raise ValidationError("final_risk must be one of Low, Medium or High.", code="invalid_risk")
    comment = (comment or "").strip()[:2000]
    if final_risk != detail["predicted_risk"] and not comment:
        raise ValidationError(
            "A comment is required when changing the AI risk category.", code="comment_required"
        )
    repo.save_review(doc_id, detail["predicted_risk"], final_risk,
                     (reviewer_name or "").strip()[:80] or None, comment or None)
    return repo.get_document_detail(doc_id)
