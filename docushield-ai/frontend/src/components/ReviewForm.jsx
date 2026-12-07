import { useEffect, useState } from 'react'
import Modal from './Modal.jsx'
import RiskBadge from './RiskBadge.jsx'
import { useToast } from './Toast.jsx'
import { useProfile } from '../hooks/useProfile.js'
import { api } from '../services/api.js'
import { pct } from '../utils/format.js'

export default function ReviewForm({ open, doc, onClose, onSaved }) {
  const notify = useToast()
  const { profile } = useProfile()
  const [finalRisk, setFinalRisk] = useState('')
  const [comment, setComment] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (open && doc) {
      setFinalRisk(doc.final_risk || doc.predicted_risk)
      setComment(doc.review_comment || '')
      setError(null)
    }
  }, [open, doc])

  if (!doc) return null
  const changed = finalRisk !== doc.predicted_risk
  const needsComment = changed && !comment.trim()

  const save = async () => {
    setSaving(true)
    setError(null)
    try {
      await api.saveReview(doc.id, { final_risk: finalRisk, comment, reviewer_name: profile?.name })
      notify('Review decision saved.', 'success')
      onSaved?.()
    } catch (e) {
      setError(e.message)
    } finally {
      setSaving(false)
    }
  }

  return (
    <Modal
      open={open}
      title={`Review: ${doc.original_name}`}
      onClose={onClose}
      footer={
        <>
          <button className="btn-secondary" onClick={onClose}>Cancel</button>
          <button className="btn-primary" onClick={save} disabled={saving || needsComment}>
            {changed ? 'Save override' : 'Confirm AI result'}
          </button>
        </>
      }
    >
      <div className="mb-4 flex items-center gap-3 rounded-lg bg-slate-50 p-3 text-sm">
        <span className="text-slate-500">AI prediction</span>
        <RiskBadge risk={doc.predicted_risk} />
        <span className="text-slate-500">at {pct(doc.confidence)} confidence</span>
      </div>
      <p className="label">Final risk category</p>
      <div className="mb-4 grid grid-cols-3 gap-2">
        {['Low', 'Medium', 'High'].map((r) => (
          <button
            key={r}
            type="button"
            onClick={() => setFinalRisk(r)}
            className={`rounded-lg border px-3 py-2 text-sm font-medium transition ${
              finalRisk === r ? 'border-brand-500 bg-brand-50 text-brand-800 ring-2 ring-brand-100' : 'border-slate-200 text-slate-600 hover:bg-slate-50'
            }`}
          >
            {r}
          </button>
        ))}
      </div>
      <label className="label" htmlFor="comment">
        Comment {changed ? <span className="text-red-600">(required when changing the category)</span> : '(optional)'}
      </label>
      <textarea id="comment" rows={4} className="input" value={comment} maxLength={2000} onChange={(e) => setComment(e.target.value)} placeholder="Reasoning for this decision…" />
      <p className="mt-2 text-xs text-slate-500">Reviewer decisions are stored separately from the original AI prediction.</p>
      {error && <p className="mt-3 rounded bg-red-50 p-2 text-sm text-red-700">{error}</p>}
    </Modal>
  )
}
