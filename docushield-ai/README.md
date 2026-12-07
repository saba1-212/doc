# DocuShield AI — AI-Assisted Document Risk & Compliance Classifier

DocuShield AI is a full-stack prototype for **preliminary** document risk and compliance
screening. Upload a PDF, DOCX or TXT file and the system will:

1. Validate the file (extension, MIME type, content signature, 10 MB size limit).
2. Extract and clean the text (pypdf / python-docx / plain text).
3. Classify the document as **Low / Medium / High** risk using TF-IDF (unigrams + bigrams) and a
   multinomial Logistic Regression model, with class probabilities.
4. Explain the prediction (TF-IDF weight × model coefficient per term: supporting and opposing terms).
5. Run independent, deterministic **policy alerts** (third-party data sale, liability limitation,
   auto-renewal, sensitive data, cross-border transfer, subcontractors, IP assignment, advertising
   tracking, unilateral changes, indefinite retention, claims waiver) and **sensitive-data checks**
   (SSN-like numbers, Luhn-valid card numbers, IBAN-like strings — always masked).
6. Suggest similar previously analysed documents (cosine similarity over TF-IDF vectors).
7. Route **every High-risk result** and **every result below the confidence threshold** (default 0.80)
   to a Manual Review queue. Reviewers record a final category and comment; the original AI prediction
   is preserved. A comment is required when the reviewer changes the category.

> ⚠️ The bundled model is trained on 390 **synthetic** template records (130 per class). Its
> predictions and confidence values are uncalibrated and **must not** be treated as legal advice or
> production compliance decisions. Human review remains essential.

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, React Router, Recharts, Framer Motion, Lucide React |
| Backend | Python 3.10+, Flask (REST API with blueprints) |
| ML | scikit-learn (TF-IDF + Logistic Regression), NumPy, SciPy, pandas, joblib |
| Parsing | pypdf, python-docx |
| Persistence | SQLite |
| Tests | pytest |

## Project structure

```
docushield-ai/
├── backend/
│   ├── app.py                  # Flask entry point, blueprints, error handling, security headers
│   ├── config.py               # Settings (paths, limits, threshold bounds) — env-overridable
│   ├── errors.py               # Structured JSON application errors
│   ├── requirements.txt
│   ├── database/db.py          # SQLite connection + schema
│   ├── models/document_model.py# Parameterised persistence operations
│   ├── routes/                 # documents, dashboard, reviews, settings (+ validators)
│   ├── services/               # document_service (upload + analysis), review_service, settings_service
│   ├── ml/                     # extraction, preprocessing, features, train, predict, explain,
│   │                           # policy_rules, similarity
│   ├── datasets/               # generate_sample_dataset.py + sample_documents.csv (390 rows)
│   └── tests/                  # test_workflow.py (workflow + validation tests)
├── frontend/
│   ├── src/pages/              # Welcome, Dashboard, Analyze, DocumentDetail, ManualReview, History, Settings
│   ├── src/components/         # RiskBadge, ConfidenceRing, DocumentTable, Modal, Toast, EmptyState, Charts, ReviewForm…
│   ├── src/layouts/            # AppShell, Sidebar, Topbar
│   ├── src/hooks/              # useApi, useProfile
│   ├── src/services/api.js     # Central API client
│   └── src/utils/format.js
└── sample_documents/           # Three small demo files (Low / Medium / High)
```

## Getting started

Requirements: **Python 3.10+** and **Node.js 18+**.

### Backend (terminal 1)

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Flask starts at http://127.0.0.1:5000. On first start the model is trained automatically from
`datasets/sample_documents.csv` and saved to `ml/artifacts/`.

### Frontend (terminal 2)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Vite proxies `/api` requests to Flask. Enter a display name on the
welcome screen (this is a **local display name only**, not authentication).

### Production build (optional)

```bash
cd frontend && npm run build
cd ../backend && python app.py
```

If `frontend/dist` exists, Flask serves the built frontend at http://127.0.0.1:5000. A real deployment
should add a production WSGI server (e.g. gunicorn/waitress), HTTPS, authentication, persistent
storage and monitoring.

### Useful commands

```bash
cd backend
python -m pytest tests -q                       # run the automated tests
python tests/test_workflow.py                   # same, run directly
python -m ml.train                              # retrain the model manually
python datasets/generate_sample_dataset.py      # regenerate the synthetic dataset
```

## REST API

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/documents/upload` | Validate, extract and store a document (multipart field `file`) |
| POST | `/api/documents/analyze` | Run analysis — body `{"document_id": 1}` |
| GET | `/api/documents` | List with `search`, `risk`, `review_status`, `date_from`, `date_to`, `sort` (created_at/name/risk/confidence), `order`, `page`, `page_size` |
| GET | `/api/documents/{id}` | Document analysis detail |
| DELETE | `/api/documents/{id}` | Delete a document, its analysis and review |
| GET | `/api/dashboard/stats` | Summary statistics and recent assessments |
| GET | `/api/dashboard/charts` | Timeline, confidence histogram, file types, top alerts |
| GET | `/api/reviews` | Pending review queue + recent decisions |
| POST | `/api/reviews/{id}` | Save decision — `{"final_risk": "Medium", "comment": "...", "reviewer_name": "..."}` |
| GET / PUT | `/api/settings` | Read / update `confidence_threshold` (0.50–0.99) |
| GET | `/api/model/info` | Model metrics (hold-out precision/recall/F1, confusion matrix) |
| GET | `/api/health` | Database and model status |

Errors are returned as JSON: `{"error": "message", "code": "machine_code"}`.

## Security & privacy notes

- Filenames are sanitised; stored files use random UUID names. Uploads go to a temp file first and are
  removed in a `finally` block.
- Extension, MIME type, signature (`%PDF-`, DOCX ZIP containing `word/document.xml`, no null bytes in
  TXT) and size are validated.
- All SQL is parameterised. JSON responses carry `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`.
- Document text is treated purely as data, never executed, and not logged. Sensitive identifiers are
  reported masked.
- Not implemented (out of scope for the prototype): real authentication / RBAC, encryption at rest,
  malware scanning, OCR for scanned PDFs, retention policy.

## Limitations & future scope

Small synthetic training data, uncalibrated confidence, no OCR, local-only profile, and threshold
changes only affect future analyses (use **Re-analyze** on a document to apply a new threshold).
Future work: representative labelled data, probability calibration, OCR, authentication and roles,
multilingual support, policy packs per jurisdiction, exportable review reports and version comparison.
