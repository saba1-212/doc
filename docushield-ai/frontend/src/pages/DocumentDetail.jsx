import { useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { AlertTriangle, ArrowLeft, ClipboardCheck, Lock, RefreshCw, ShieldAlert, Trash2 } from 'lucide-react'
import PageHeader from '../components/PageHeader.jsx'
import Loader, { ErrorBox } from '../components/Loader.jsx'
import RiskBadge, { ReviewBadge } from '../components/RiskBadge.jsx'
import ConfidenceRing from '../components/ConfidenceRing.jsx'
import Modal from '../components/Modal.jsx'
import ReviewForm from '../components/ReviewForm.jsx'
import { ProbabilityBars } from '../components/Charts.jsx'
import { useToast } from '../components/Toast.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'
import { dateTime, fileSize, pct, RISK_COLORS } from '../utils/format.js'

const SEVERITY = {
  high: 'border-red-200 bg-red-50 text-red-800',
  medium: 'border-amber-200 bg-amber-50 text-amber-800',
  low: 'border-slate-200 bg-slate-50 text-slate-700',
}

function TermList({ title, terms, color }) {
  const max = Math.max(...terms.map((t) => Math.abs(t.weight)), 0.0001)
  return (
    <div>
      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">{title}</p>
      {terms.length === 0 ? (
        <p className="text-sm text-slate-400">None</p>
      ) : (
        <ul className="space-y-1.5">
          {terms.map((t) => (
            <li key={t.term} className="flex items-center gap-2 text-sm">
              <span className="w-40 truncate text-slate-700" title={t.term}>{t.term}</span>
              <div className="h-2 flex-1 rounded bg-slate-100">
                <div className="h-2 rounded" style={{ width: `${(Math.abs(t.weight) / max) * 100}%`, background: color }} />
              </div>
              <span className="w-14 text-right font-mono text-xs text-slate-500">{t.weight.toFixed(3)}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  )
}

export default function DocumentDetail() {
  const { id } = useParams()
  const navigate = useNavigate()
  const notify = useToast()
  const { data, error, loading, reload } = useApi(() => api.getDocument(id), [id])
  const [confirmDelete, setConfirmDelete] = useState(false)
  const [reviewOpen, setReviewOpen] = useState(false)
  const [busy, setBusy] = useState(false)

  if (loading) return <Loader />
  if (error) return <ErrorBox error={error} onRetry={reload} />
  const d = data.document
  const analyzed = !!d.predicted_risk

  const reanalyze = async () => {
    setBusy(true)
    try {
      await api.analyzeDocument(d.id)
      notify('Analysis refreshed with the current threshold.', 'success')
      reload()
    } catch (e) {
      notify(e.message, 'error')
    } finally {
      setBusy(false)
    }
  }

  const remove = async () => {
    try {
      await api.deleteDocument(d.id)
      notify('Document deleted.', 'success')
      navigate('/history')
    } catch (e) {
      notify(e.message, 'error')
    }
  }

  return (
    <>
      <Link to="/history" className="mb-3 inline-flex items-center gap-1 text-sm text-slate-500 hover:text-slate-800">
        <ArrowLeft size={14} /> Back to history
      </Link>
      <PageHeader
        title={d.original_name}
        subtitle={`${d.file_type.toUpperCase()} · ${fileSize(d.file_size)} · ${d.word_count} words · uploaded ${dateTime(d.created_at)}${d.uploaded_by ? ` by ${d.uploaded_by}` : ''}`}
        actions={
          <>
            <button className="btn-secondary" onClick={reanalyze} disabled={busy}>
              <RefreshCw size={16} className={busy ? 'animate-spin' : ''} /> {analyzed ? 'Re-analyze' : 'Analyze'}
            </button>
            {analyzed && (
              <button className="btn-primary" onClick={() => setReviewOpen(true)}>
                <ClipboardCheck size={16} /> {d.review_status === 'reviewed' ? 'Update review' : 'Review'}
              </button>
            )}
            <button className="btn-secondary text-red-600" onClick={() => setConfirmDelete(true)} aria-label="Delete document">
              <Trash2 size={16} />
            </button>
          </>
        }
      />

      {!analyzed ? (
        <div className="card card-pad text-sm text-slate-600">This document has been uploaded but not analyzed yet.</div>
      ) : (
        <>
          <div className="grid gap-6 lg:grid-cols-3">
            <div className="card card-pad flex items-center gap-5">
              <ConfidenceRing value={d.confidence} risk={d.predicted_risk} />
              <div>
                <p className="text-xs text-slate-500">AI risk level</p>
                <p className="text-3xl font-extrabold" style={{ color: RISK_COLORS[d.predicted_risk] }}>
                  {d.predicted_risk.toUpperCase()}
                </p>
                <p className="mt-1 text-xs text-slate-500">Threshold used: {pct(d.threshold_used)}</p>
                <p className="text-xs text-slate-400">Model v{d.model_version}</p>
              </div>
            </div>
            <div className="card card-pad lg:col-span-2">
              <div className="mb-2 flex items-center justify-between">
                <h2 className="h-section">Recommended next step</h2>
                <ReviewBadge status={d.review_status} />
              </div>
              <p className="text-sm text-slate-700">{d.recommendation}</p>
              {d.review_required && (
                <p className="mt-2 flex items-center gap-1.5 text-sm text-amber-700">
                  <AlertTriangle size={15} /> Routed to manual review: {d.review_reason}
                </p>
              )}
              {d.final_risk && (
                <div className="mt-3 rounded-lg border border-brand-200 bg-brand-50 p-3 text-sm">
                  <p className="font-medium text-brand-800">
                    Reviewer decision: <RiskBadge risk={d.final_risk} />{' '}
                    <span className="text-xs font-normal text-slate-500">
                      by {d.reviewer_name || 'reviewer'} on {dateTime(d.decided_at)}
                    </span>
                  </p>
                  {d.review_comment && <p className="mt-1 text-slate-600">“{d.review_comment}”</p>}
                  <p className="mt-1 text-xs text-slate-500">The original AI prediction ({d.predicted_risk}) is preserved.</p>
                </div>
              )}
              <p className="mt-3 text-xs text-amber-700">
                * AI output is preliminary and requires human verification. Confidence is an uncalibrated model estimate.
              </p>
            </div>
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            <div className="card card-pad">
              <h2 className="h-section mb-4">Class probabilities</h2>
              <ProbabilityBars probabilities={d.probabilities} />
            </div>
            <div className="card card-pad lg:col-span-2">
              <h2 className="h-section mb-1">Model explanation</h2>
              <p className="mb-4 text-xs text-slate-500">
                Term contribution = TF-IDF weight × Logistic Regression coefficient for the predicted class ({d.predicted_risk}).
              </p>
              <div className="grid gap-6 md:grid-cols-2">
                <TermList title={`Supporting ${d.predicted_risk}`} terms={d.explanation.supporting} color={RISK_COLORS[d.predicted_risk]} />
                <TermList title={`Opposing ${d.predicted_risk}`} terms={d.explanation.opposing} color="#94a3b8" />
              </div>
            </div>
          </div>

          <div className="card card-pad mt-6">
            <h2 className="h-section mb-1 flex items-center gap-2"><ShieldAlert size={18} className="text-amber-600" /> Policy alerts</h2>
            <p className="mb-4 text-xs text-slate-500">
              Independent rule-based patterns identify clauses for attention. They are separate from the model prediction and are not findings of non-compliance.
            </p>
            {d.policy_alerts.length === 0 ? (
              <p className="text-sm text-slate-500">No policy patterns matched.</p>
            ) : (
              <div className="grid gap-3 md:grid-cols-2">
                {d.policy_alerts.map((a) => (
                  <div key={a.id} className={`rounded-lg border p-3 ${SEVERITY[a.severity]}`}>
                    <div className="flex items-center justify-between">
                      <p className="font-semibold">{a.title}</p>
                      <span className="text-xs uppercase">{a.severity} · {a.match_count}×</span>
                    </div>
                    <p className="mt-1 text-xs opacity-80">{a.guidance}</p>
                    {a.snippets.map((s, i) => (
                      <p key={i} className="mt-2 rounded bg-white/70 p-2 text-xs italic text-slate-700">{s}</p>
                    ))}
                  </div>
                ))}
              </div>
            )}
            {d.sensitive_data.length > 0 && (
              <div className="mt-5">
                <p className="mb-2 flex items-center gap-1.5 text-sm font-semibold text-slate-700"><Lock size={15} /> Sensitive data patterns (masked)</p>
                <div className="flex flex-wrap gap-2">
                  {d.sensitive_data.map((s, i) => (
                    <span key={i} className="rounded-full bg-slate-100 px-3 py-1 font-mono text-xs text-slate-700">
                      {s.type}: {s.masked}
                    </span>
                  ))}
                </div>
              </div>
            )}
          </div>

          <div className="mt-6 grid gap-6 lg:grid-cols-3">
            <div className="card card-pad">
              <h2 className="h-section mb-1">Similar documents</h2>
              <p className="mb-3 text-xs text-slate-500">Cosine similarity over TF-IDF vectors. Textual resemblance only.</p>
              {d.similar_documents.length === 0 ? (
                <p className="text-sm text-slate-500">No similar documents found.</p>
              ) : (
                <ul className="space-y-2">
                  {d.similar_documents.map((s) => (
                    <li key={s.id} className="flex items-center justify-between text-sm">
                      <Link to={`/documents/${s.id}`} className="truncate text-slate-700 hover:text-brand-600">{s.name}</Link>
                      <span className="flex items-center gap-2"><RiskBadge risk={s.risk} /> <span className="text-xs text-slate-500">{pct(s.similarity)}</span></span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="card card-pad lg:col-span-2">
              <h2 className="h-section mb-3">Extracted text</h2>
              <pre className="max-h-80 overflow-y-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-4 font-sans text-sm text-slate-700">
                {d.preview}{d.text_truncated && '…'}
              </pre>
            </div>
          </div>
        </>
      )}

      <Modal
        open={confirmDelete}
        title="Delete document?"
        onClose={() => setConfirmDelete(false)}
        footer={
          <>
            <button className="btn-secondary" onClick={() => setConfirmDelete(false)}>Cancel</button>
            <button className="btn-danger" onClick={remove}>Delete</button>
          </>
        }
      >
        <p className="text-sm text-slate-600">
          This permanently removes <strong>{d.original_name}</strong>, its analysis and any review decision.
        </p>
      </Modal>

      <ReviewForm
        open={reviewOpen}
        doc={d}
        onClose={() => setReviewOpen(false)}
        onSaved={() => { setReviewOpen(false); reload() }}
      />
    </>
  )
}
