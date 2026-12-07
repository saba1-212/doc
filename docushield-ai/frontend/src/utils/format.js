export const pct = (v, digits = 0) => (v == null ? '—' : `${(v * 100).toFixed(digits)}%`)

export const fileSize = (bytes) => {
  if (bytes == null) return '—'
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / 1024 / 1024).toFixed(1)} MB`
}

export const dateTime = (iso) => {
  if (!iso) return '—'
  const d = new Date(iso.endsWith('Z') ? iso : `${iso}Z`)
  return d.toLocaleString(undefined, { dateStyle: 'medium', timeStyle: 'short' })
}

export const RISK_COLORS = { Low: '#3f9e78', Medium: '#d99a32', High: '#cc5a52' }

export const REVIEW_LABELS = {
  pending: 'Pending',
  reviewed: 'Reviewed',
  not_required: 'Not required',
}
