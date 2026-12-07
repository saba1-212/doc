"""End-to-end workflow and validation tests for the DocuShield AI API.

Run:  python -m pytest tests -q        (from the backend directory)
  or: python tests/test_workflow.py
"""
import io
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import create_app  # noqa: E402
from tests.helpers import make_blank_pdf, make_docx, make_text_pdf  # noqa: E402

HIGH_RISK_PRIVACY = (
    "This Privacy Policy explains how the Company collects and uses personal information. "
    "The Company may sell personal data to third parties including advertisers and data brokers "
    "without further consent. Sensitive personal data including health records, biometric data and "
    "social security numbers is collected and shared. Location, browsing history and contacts are "
    "tracked across third party sites for targeted advertising. The Company may change these terms "
    "at any time without notice and at its sole discretion. The Company may retain personal data "
    "indefinitely, including after account deletion. The User waives all rights to bring any claim "
    "or participate in any class action against the Company."
)

LOW_RISK_NDA = (
    "This Non-Disclosure Agreement is entered into between the Provider and the Client to protect "
    "confidential information. Confidentiality obligations are mutual and limited to clearly marked "
    "information. Confidential information will be returned or securely destroyed at the end of the "
    "agreement. Either party may terminate this agreement with thirty days written notice without "
    "penalty. All data is encrypted in transit and at rest using industry standard security controls. "
    "Disputes will first be resolved through good faith negotiation and mediation. Each party remains "
    "responsible for its own obligations under applicable law."
)

MEDIUM_VENDOR = (
    "This Vendor Agreement describes the supply of goods and services by the Vendor to the Customer. "
    "This agreement renews automatically for successive one year terms unless cancelled sixty days "
    "before renewal. Liability of the Vendor is limited to the fees paid in the twelve months preceding "
    "the claim. The Vendor may engage subcontractors to perform part of the services with notice to "
    "the Customer. Late payments accrue interest at one and a half percent per month. Prices may be "
    "adjusted annually in line with inflation upon written notice."
)


@pytest.fixture()
def client(tmp_path):
    app = create_app({
        "TESTING": True,
        "DATABASE_PATH": str(tmp_path / "test.db"),
        "UPLOAD_DIR": str(tmp_path / "uploads"),
        "MAX_UPLOAD_BYTES": 200 * 1024,
    })
    return app.test_client()


def upload(client, data, name, mime):
    return client.post(
        "/api/documents/upload",
        data={"file": (io.BytesIO(data), name, mime), "uploaded_by": "Tester"},
        content_type="multipart/form-data",
    )


def upload_and_analyze(client, data, name, mime):
    r = upload(client, data, name, mime)
    assert r.status_code == 201, r.get_json()
    doc_id = r.get_json()["document"]["id"]
    r = client.post("/api/documents/analyze", json={"document_id": doc_id})
    assert r.status_code == 200, r.get_json()
    return r.get_json()["analysis"]


# ------------------------------------------------------------------ workflow
def test_full_workflow(client):
    # health + empty dashboard
    h = client.get("/api/health")
    assert h.status_code == 200 and h.get_json()["status"] == "ok"
    assert h.headers["X-Content-Type-Options"] == "nosniff"
    assert "no-store" in h.headers["Cache-Control"]
    stats = client.get("/api/dashboard/stats").get_json()
    assert stats["total_documents"] == 0 and stats["pending_review"] == 0

    # high-risk privacy policy (PDF) -> manual review
    high = upload_and_analyze(client, make_text_pdf(HIGH_RISK_PRIVACY), "Privacy_Policy.pdf",
                              "application/pdf")
    assert high["predicted_risk"] == "High"
    assert high["review_status"] == "pending"
    assert "High risk rule" in high["review_reason"]
    assert abs(sum(high["probabilities"].values()) - 1.0) < 0.01
    assert high["explanation"]["supporting"], "expected explanatory terms"
    alert_ids = {a["id"] for a in high["policy_alerts"]}
    assert {"third_party_sale", "sensitive_data", "advertising_tracking"} <= alert_ids

    # low-risk NDA (DOCX) -> Low, similarity list returns earlier docs
    low = upload_and_analyze(client, make_docx([LOW_RISK_NDA]), "NDA.docx",
                             "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    assert low["predicted_risk"] == "Low"
    assert isinstance(low["similar_documents"], list)

    # medium vendor (TXT) and a near-duplicate to exercise similarity
    upload_and_analyze(client, MEDIUM_VENDOR.encode(), "Vendor.txt", "text/plain")
    dup = upload_and_analyze(client, (MEDIUM_VENDOR + " Notices must be in writing.").encode(),
                             "Vendor_copy.txt", "text/plain")
    assert dup["similar_documents"] and dup["similar_documents"][0]["name"] == "Vendor.txt"
    assert dup["similar_documents"][0]["similarity"] > 0.8

    # review queue
    queue = client.get("/api/reviews").get_json()["pending"]
    assert any(item["id"] == high["id"] for item in queue)

    # changing the category without a comment is rejected
    r = client.post(f"/api/reviews/{high['id']}", json={"final_risk": "Medium"})
    assert r.status_code == 400 and r.get_json()["code"] == "comment_required"

    # override with comment keeps the AI prediction
    r = client.post(f"/api/reviews/{high['id']}",
                    json={"final_risk": "Medium", "comment": "Clauses negotiated out.",
                          "reviewer_name": "Reviewer"})
    assert r.status_code == 200
    doc = r.get_json()["document"]
    assert doc["predicted_risk"] == "High" and doc["final_risk"] == "Medium"
    assert doc["review_status"] == "reviewed"
    assert all(item["id"] != high["id"] for item in client.get("/api/reviews").get_json()["pending"])

    # dashboard updated
    stats = client.get("/api/dashboard/stats").get_json()
    assert stats["total_documents"] == 4 and stats["analyzed"] == 4
    assert stats["reviewed"] == 1 and stats["overrides"] == 1
    charts = client.get("/api/dashboard/charts").get_json()
    assert {"timeline", "file_types", "confidence_histogram", "top_alerts"} <= set(charts)

    # history: search, filter, sort, pagination
    res = client.get("/api/documents?search=Vendor&sort=name&order=asc").get_json()
    assert [i["original_name"] for i in res["items"]] == ["Vendor.txt", "Vendor_copy.txt"]
    res = client.get("/api/documents?risk=Medium").get_json()
    assert any(i["id"] == high["id"] for i in res["items"])  # final reviewer risk is used
    res = client.get("/api/documents?page_size=2&page=2").get_json()
    assert res["total"] == 4 and len(res["items"]) == 2
    assert client.get("/api/documents?sort=bogus").status_code == 400
    assert client.get("/api/documents?date_from=2026-13-01").status_code == 400

    # settings
    s = client.get("/api/settings").get_json()
    assert s["confidence_threshold"] == 0.8
    assert client.put("/api/settings", json={"confidence_threshold": 1.5}).status_code == 400
    assert client.put("/api/settings", json={"confidence_threshold": 0.99}).status_code == 200
    again = upload_and_analyze(client, make_docx([LOW_RISK_NDA]), "NDA2.docx",
                               "application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    if again["confidence"] < 0.99:
        assert again["review_status"] == "pending" and "Low confidence" in again["review_reason"]

    # delete
    assert client.delete(f"/api/documents/{low['id']}").status_code == 200
    assert client.get(f"/api/documents/{low['id']}").status_code == 404
    assert client.delete(f"/api/documents/{low['id']}").status_code == 404

    # model metrics
    info = client.get("/api/model/info").get_json()
    assert info["n_samples"] == 390 and set(info["classes"]) == {"Low", "Medium", "High"}


# ------------------------------------------------------------------ validation
def test_rejects_unsupported_extension(client):
    r = upload(client, b"hello world " * 20, "notes.exe", "application/octet-stream")
    assert r.status_code == 400 and r.get_json()["code"] == "unsupported_type"


def test_rejects_fake_pdf(client):
    r = upload(client, b"this is not really a pdf " * 10, "fake.pdf", "application/pdf")
    assert r.status_code == 400 and r.get_json()["code"] == "invalid_signature"


def test_rejects_mime_mismatch(client):
    r = upload(client, LOW_RISK_NDA.encode(), "doc.txt", "application/pdf")
    assert r.status_code == 400 and r.get_json()["code"] == "mime_mismatch"


def test_rejects_empty_and_short(client):
    r = upload(client, b"", "empty.txt", "text/plain")
    assert r.status_code == 422
    r = upload(client, b"too short", "short.txt", "text/plain")
    assert r.status_code == 422 and r.get_json()["code"] == "insufficient_text"


def test_scanned_pdf_insufficient_text(client):
    r = upload(client, make_blank_pdf(), "scan.pdf", "application/pdf")
    assert r.status_code == 422
    assert "OCR" in r.get_json()["error"]


def test_rejects_oversized_file(client):
    r = upload(client, b"a" * (300 * 1024), "big.txt", "text/plain")
    assert r.status_code in (400, 413) and r.get_json()["code"] == "file_too_large"


def test_rejects_binary_txt(client):
    r = upload(client, b"abc\x00def" * 50, "bin.txt", "text/plain")
    assert r.status_code == 400 and r.get_json()["code"] == "invalid_signature"


def test_filename_is_sanitized(client):
    r = upload(client, LOW_RISK_NDA.encode(), "../../etc/<passwd>.txt", "text/plain")
    assert r.status_code == 201
    name = r.get_json()["document"]["original_name"]
    assert "/" not in name and "<" not in name and ".." not in name


def test_analyze_validates_id(client):
    assert client.post("/api/documents/analyze", json={"document_id": "abc"}).status_code == 400
    assert client.post("/api/documents/analyze", json={"document_id": 999}).status_code == 404


def test_sensitive_data_is_masked(client):
    text = LOW_RISK_NDA + " Contact SSN 123-45-6789 and card 4111 1111 1111 1111 for billing."
    a = upload_and_analyze(client, text.encode(), "pii.txt", "text/plain")
    masked = {f["type"]: f["masked"] for f in a["sensitive_data"]}
    assert masked["SSN-like number"].endswith("6789") and "123" not in masked["SSN-like number"]
    assert masked["Payment card number"].endswith("1111")
    assert "4111111111111111" not in str(a)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
