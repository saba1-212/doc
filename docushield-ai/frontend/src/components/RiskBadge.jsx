const STYLES = {
  Low: 'bg-emerald-50 text-emerald-700 ring-emerald-200',
  Medium: 'bg-amber-50 text-amber-700 ring-amber-200',
  High: 'bg-red-50 text-red-700 ring-red-200',
}

export default function RiskBadge({ risk, size = 'sm' }) {
  if (!risk) return <span className="text-xs text-slate-400">Not analyzed</span>
  const pad = size === 'lg' ? 'px-3 py-1 text-sm' : 'px-2 py-0.5 text-xs'
  return (
    <span className={`inline-flex items-center rounded-full font-semibold ring-1 ring-inset ${pad} ${STYLES[risk]}`}>
      {risk}
    </span>
  )
}

const REVIEW_STYLES = {
  pending: 'bg-amber-100 text-amber-800',
  reviewed: 'bg-brand-100 text-brand-800',
  not_required: 'bg-slate-100 text-slate-600',
}
const REVIEW_TEXT = { pending: 'Pending', reviewed: 'Reviewed', not_required: 'Not required' }

export function ReviewBadge({ status }) {
  if (!status) return null
  return (
    <span className={`rounded px-2 py-0.5 text-xs font-medium ${REVIEW_STYLES[status]}`}>
      {REVIEW_TEXT[status]}
    </span>
  )
}
