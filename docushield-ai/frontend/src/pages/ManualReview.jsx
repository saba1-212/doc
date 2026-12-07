import { useState } from 'react'
import { Link, useOutletContext } from 'react-router-dom'
import { ClipboardCheck } from 'lucide-react'
import PageHeader from '../components/PageHeader.jsx'
import Loader, { ErrorBox } from '../components/Loader.jsx'
import EmptyState from '../components/EmptyState.jsx'
import RiskBadge from '../components/RiskBadge.jsx'
import ReviewForm from '../components/ReviewForm.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'
import { dateTime, pct } from '../utils/format.js'

export default function ManualReview() {
  const { data, error, loading, reload } = useApi(() => api.reviews(), [])
  const { refreshPending } = useOutletContext() || {}
  const [active, setActive] = useState(null)

  const open = async (id) => {
    const res = await api.getDocument(id)
    setActive(res.document)
  }

  return (
    <>
      <PageHeader title="Manual Review Queue" subtitle="Human verification for high-risk or low-confidence results." />
      {loading && <Loader />}
      <ErrorBox error={error} onRetry={reload} />
      {data && (
        <>
          <div className="card card-pad">
            <h2 className="h-section mb-4">Documents awaiting human verification</h2>
            {data.pending.length === 0 ? (
              <EmptyState icon={ClipboardCheck} title="Queue is clear" message="High-risk and low-confidence results will appear here for review." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                    <tr>
                      <th className="py-3 pr-4">Document</th>
                      <th className="py-3 pr-4">AI risk</th>
                      <th className="py-3 pr-4">Confidence</th>
                      <th className="py-3 pr-4">Reason</th>
                      <th className="py-3 pr-4">Analyzed</th>
                      <th className="py-3">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.pending.map((d) => (
                      <tr key={d.id}>
                        <td className="py-3 pr-4">
                          <Link to={`/documents/${d.id}`} className="font-medium text-slate-800 hover:text-brand-600">{d.original_name}</Link>
                        </td>
                        <td className="py-3 pr-4"><RiskBadge risk={d.predicted_risk} /></td>
                        <td className="py-3 pr-4">{pct(d.confidence)}</td>
                        <td className="py-3 pr-4 text-slate-600">{d.review_reason}</td>
                        <td className="py-3 pr-4 text-xs text-slate-500">{dateTime(d.analyzed_at)}</td>
                        <td className="py-3">
                          <button className="btn-primary px-3 py-1.5" onClick={() => open(d.id)}>Review</button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            <p className="mt-4 text-xs text-slate-500">Reviewer decisions are stored separately from the original AI prediction.</p>
          </div>

          <div className="card card-pad mt-6">
            <h2 className="h-section mb-4">Recent decisions</h2>
            {data.recent.length === 0 ? (
              <p className="text-sm text-slate-500">No review decisions yet.</p>
            ) : (
              <ul className="divide-y divide-slate-100">
                {data.recent.map((r) => (
                  <li key={r.id} className="flex flex-wrap items-center justify-between gap-2 py-3 text-sm">
                    <div>
                      <Link to={`/documents/${r.document_id}`} className="font-medium text-slate-800 hover:text-brand-600">{r.original_name}</Link>
                      {r.comment && <p className="text-xs text-slate-500">“{r.comment}”</p>}
                    </div>
                    <div className="flex items-center gap-2 text-xs text-slate-500">
                      AI <RiskBadge risk={r.ai_risk} /> → Final <RiskBadge risk={r.final_risk} />
                      <span>· {r.reviewer_name || 'reviewer'} · {dateTime(r.decided_at)}</span>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
      <ReviewForm
        open={!!active}
        doc={active}
        onClose={() => setActive(null)}
        onSaved={() => { setActive(null); reload(); refreshPending?.() }}
      />
    </>
  )
}
