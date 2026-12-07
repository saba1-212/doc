from flask import Blueprint, jsonify, request

from models import document_model as repo
from routes.validators import parse_int

bp = Blueprint("dashboard", __name__, url_prefix="/api/dashboard")


@bp.get("/stats")
def stats():
    return jsonify(repo.dashboard_stats())


@bp.get("/charts")
def charts():
    days = parse_int(request.args.get("days"), "days", default=14, minimum=1, maximum=365)
    return jsonify(repo.dashboard_charts(days))
