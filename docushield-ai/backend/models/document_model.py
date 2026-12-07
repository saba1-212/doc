"""Persistence operations. All SQL is parameterised."""
import json

from database.db import get_db, transaction

SORTABLE = {
    "created_at": "d.created_at",
    "name": "d.original_name",
    "risk": "CASE a.predicted_risk WHEN 'Low' THEN 1 WHEN 'Medium' THEN 2 WHEN 'High' THEN 3 ELSE 0 END",
    "confidence": "a.confidence",
}

JSON_FIELDS = ("probabilities", "explanation", "policy_alerts", "sensitive_data", "similar_documents")


def _row_to_dict(row):
    if row is None:
        return None
    data = dict(row)
    for f in JSON_FIELDS:
        if f in data and data[f] is not None:
            data[f] = json.loads(data[f])
    return data


# ---------------------------------------------------------------- documents
def insert_document(doc):
    with transaction() as db:
        cur = db.execute(
            """INSERT INTO documents(original_name, stored_name, file_type, file_size,
                   extracted_text, char_count, word_count, page_count, uploaded_by)
               VALUES (?,?,?,?,?,?,?,?,?)""",
            (
                doc["original_name"], doc["stored_name"], doc["file_type"], doc["file_size"],
                doc["extracted_text"], doc["char_count"], doc["word_count"],
                doc.get("page_count"), doc.get("uploaded_by"),
            ),
        )
        return cur.lastrowid


def get_document(doc_id):
    row = get_db().execute("SELECT * FROM documents WHERE id = ?", (doc_id,)).fetchone()
    return dict(row) if row else None


def delete_document(doc_id):
    with transaction() as db:
        cur = db.execute("DELETE FROM documents WHERE id = ?", (doc_id,))
        return cur.rowcount > 0


def get_document_detail(doc_id):
    row = get_db().execute(
        """SELECT d.*, a.predicted_risk, a.confidence, a.probabilities, a.explanation,
                  a.policy_alerts, a.sensitive_data, a.similar_documents, a.threshold_used,
                  a.review_required, a.review_reason, a.review_status, a.model_version,
                  a.analyzed_at,
                  r.final_risk, r.reviewer_name, r.comment AS review_comment, r.decided_at
           FROM documents d
           LEFT JOIN analyses a ON a.document_id = d.id
           LEFT JOIN reviews  r ON r.document_id = d.id
           WHERE d.id = ?""",
        (doc_id,),
    ).fetchone()
    return _row_to_dict(row)


def list_documents(search=None, risk=None, review_status=None, date_from=None, date_to=None,
                   sort="created_at", order="desc", page=1, page_size=20):
    where, params = [], []
    if search:
        where.append("(d.original_name LIKE ? ESCAPE '\\' OR d.extracted_text LIKE ? ESCAPE '\\')")
        like = "%" + search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        params += [like, like]
    if risk:
        where.append("COALESCE(r.final_risk, a.predicted_risk) = ?")
        params.append(risk)
    if review_status:
        if review_status == "unanalyzed":
            where.append("a.id IS NULL")
        else:
            where.append("a.review_status = ?")
            params.append(review_status)
    if date_from:
        where.append("date(d.created_at) >= date(?)")
        params.append(date_from)
    if date_to:
        where.append("date(d.created_at) <= date(?)")
        params.append(date_to)
    where_sql = ("WHERE " + " AND ".join(where)) if where else ""
    order_sql = f"{SORTABLE[sort]} {'ASC' if order == 'asc' else 'DESC'}, d.id DESC"

    base = f"""FROM documents d
               LEFT JOIN analyses a ON a.document_id = d.id
               LEFT JOIN reviews r  ON r.document_id = d.id
               {where_sql}"""
    db = get_db()
    total = db.execute(f"SELECT COUNT(*) {base}", params).fetchone()[0]
    rows = db.execute(
        f"""SELECT d.id, d.original_name, d.file_type, d.file_size, d.word_count, d.status,
                   d.uploaded_by, d.created_at, a.predicted_risk, a.confidence,
                   a.review_status, a.review_reason, r.final_risk
            {base} ORDER BY {order_sql} LIMIT ? OFFSET ?""",
        params + [page_size, (page - 1) * page_size],
    ).fetchall()
    return [dict(r) for r in rows], total


def analyzed_texts(exclude_id=None):
    rows = get_db().execute(
        """SELECT d.id, d.original_name, d.extracted_text,
                  COALESCE(r.final_risk, a.predicted_risk) AS risk
           FROM documents d JOIN analyses a ON a.document_id = d.id
           LEFT JOIN reviews r ON r.document_id = d.id
           WHERE d.id != ?""",
        (exclude_id or -1,),
    ).fetchall()
    return [dict(r) for r in rows]


# ---------------------------------------------------------------- analyses
def save_analysis(doc_id, a):
    with transaction() as db:
        db.execute("DELETE FROM reviews WHERE document_id = ?", (doc_id,))
        db.execute(
            """INSERT INTO analyses(document_id, predicted_risk, confidence, probabilities,
                   explanation, policy_alerts, sensitive_data, similar_documents, threshold_used,
                   review_required, review_reason, review_status, model_version)
               VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)
               ON CONFLICT(document_id) DO UPDATE SET
                   predicted_risk=excluded.predicted_risk, confidence=excluded.confidence,
                   probabilities=excluded.probabilities, explanation=excluded.explanation,
                   policy_alerts=excluded.policy_alerts, sensitive_data=excluded.sensitive_data,
                   similar_documents=excluded.similar_documents,
                   threshold_used=excluded.threshold_used,
                   review_required=excluded.review_required,
                   review_reason=excluded.review_reason, review_status=excluded.review_status,
                   model_version=excluded.model_version,
                   analyzed_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')""",
            (
                doc_id, a["predicted_risk"], a["confidence"], json.dumps(a["probabilities"]),
                json.dumps(a["explanation"]), json.dumps(a["policy_alerts"]),
                json.dumps(a["sensitive_data"]), json.dumps(a["similar_documents"]),
                a["threshold_used"], int(a["review_required"]), a["review_reason"],
                a["review_status"], a.get("model_version"),
            ),
        )
        db.execute("UPDATE documents SET status = 'analyzed' WHERE id = ?", (doc_id,))


# ---------------------------------------------------------------- reviews
def pending_reviews():
    rows = get_db().execute(
        """SELECT d.id, d.original_name, d.file_type, d.created_at, a.predicted_risk,
                  a.confidence, a.review_reason, a.analyzed_at
           FROM documents d JOIN analyses a ON a.document_id = d.id
           WHERE a.review_status = 'pending'
           ORDER BY CASE a.predicted_risk WHEN 'High' THEN 0 ELSE 1 END, a.confidence ASC"""
    ).fetchall()
    return [dict(r) for r in rows]


def recent_reviews(limit=10):
    rows = get_db().execute(
        """SELECT r.*, d.original_name FROM reviews r JOIN documents d ON d.id = r.document_id
           ORDER BY r.decided_at DESC, r.id DESC LIMIT ?""",
        (limit,),
    ).fetchall()
    return [dict(r) for r in rows]


def save_review(doc_id, ai_risk, final_risk, reviewer_name, comment):
    with transaction() as db:
        db.execute(
            """INSERT INTO reviews(document_id, ai_risk, final_risk, reviewer_name, comment)
               VALUES (?,?,?,?,?)
               ON CONFLICT(document_id) DO UPDATE SET final_risk=excluded.final_risk,
                   reviewer_name=excluded.reviewer_name, comment=excluded.comment,
                   decided_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')""",
            (doc_id, ai_risk, final_risk, reviewer_name, comment),
        )
        db.execute("UPDATE analyses SET review_status = 'reviewed' WHERE document_id = ?", (doc_id,))


# ---------------------------------------------------------------- settings
def get_setting(key, default=None):
    row = get_db().execute("SELECT value FROM settings WHERE key = ?", (key,)).fetchone()
    return row["value"] if row else default


def set_setting(key, value):
    with transaction() as db:
        db.execute(
            """INSERT INTO settings(key, value) VALUES (?, ?)
               ON CONFLICT(key) DO UPDATE SET value=excluded.value,
                   updated_at=strftime('%Y-%m-%dT%H:%M:%SZ','now')""",
            (key, str(value)),
        )


# ---------------------------------------------------------------- dashboard
def dashboard_stats():
    db = get_db()
    row = db.execute(
        """SELECT
             (SELECT COUNT(*) FROM documents) AS total_documents,
             (SELECT COUNT(*) FROM analyses) AS analyzed,
             (SELECT COUNT(*) FROM analyses WHERE predicted_risk='Low') AS low,
             (SELECT COUNT(*) FROM analyses WHERE predicted_risk='Medium') AS medium,
             (SELECT COUNT(*) FROM analyses WHERE predicted_risk='High') AS high,
             (SELECT COUNT(*) FROM analyses WHERE review_status='pending') AS pending_review,
             (SELECT COUNT(*) FROM reviews) AS reviewed,
             (SELECT COUNT(*) FROM reviews WHERE ai_risk != final_risk) AS overrides,
             (SELECT AVG(confidence) FROM analyses) AS avg_confidence,
             (SELECT COUNT(*) FROM documents
                WHERE created_at >= strftime('%Y-%m-%dT%H:%M:%SZ','now','-7 days')) AS this_week"""
    ).fetchone()
    stats = dict(row)
    stats["avg_confidence"] = round(stats["avg_confidence"], 4) if stats["avg_confidence"] else None
    recent = db.execute(
        """SELECT d.id, d.original_name, d.created_at, a.predicted_risk, a.confidence,
                  a.review_status, r.final_risk
           FROM documents d JOIN analyses a ON a.document_id = d.id
           LEFT JOIN reviews r ON r.document_id = d.id
           ORDER BY a.analyzed_at DESC, d.id DESC LIMIT 5"""
    ).fetchall()
    stats["recent"] = [dict(r) for r in recent]
    return stats


def dashboard_charts(days=14):
    db = get_db()
    timeline = db.execute(
        """SELECT date(a.analyzed_at) AS day,
                  SUM(a.predicted_risk='Low') AS Low,
                  SUM(a.predicted_risk='Medium') AS Medium,
                  SUM(a.predicted_risk='High') AS High
           FROM analyses a
           WHERE a.analyzed_at >= strftime('%Y-%m-%dT%H:%M:%SZ','now', ?)
           GROUP BY day ORDER BY day""",
        (f"-{int(days)} days",),
    ).fetchall()
    by_type = db.execute(
        """SELECT d.file_type AS type, COUNT(*) AS count FROM documents d GROUP BY d.file_type"""
    ).fetchall()
    conf_rows = db.execute("SELECT confidence FROM analyses").fetchall()
    buckets = {f"{b}-{b + 10}%": 0 for b in range(30, 100, 10)}
    for r in conf_rows:
        b = min(max(int(r["confidence"] * 100) // 10 * 10, 30), 90)
        buckets[f"{b}-{b + 10}%"] += 1
    alerts = db.execute("SELECT policy_alerts FROM analyses").fetchall()
    alert_counts = {}
    for r in alerts:
        for al in json.loads(r["policy_alerts"]):
            alert_counts[al["title"]] = alert_counts.get(al["title"], 0) + 1
    return {
        "timeline": [dict(r) for r in timeline],
        "file_types": [dict(r) for r in by_type],
        "confidence_histogram": [{"range": k, "count": v} for k, v in buckets.items()],
        "top_alerts": sorted(
            [{"alert": k, "count": v} for k, v in alert_counts.items()],
            key=lambda x: -x["count"],
        )[:8],
    }
