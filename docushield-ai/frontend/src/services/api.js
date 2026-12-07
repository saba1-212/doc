// Central API client. All requests go through /api (proxied to Flask in dev).
const BASE = import.meta.env.VITE_API_BASE || '/api'

export class ApiError extends Error {
  constructor(message, code, status) {
    super(message)
    this.code = code
    this.status = status
  }
}

async function request(path, { method = 'GET', body, form } = {}) {
  const opts = { method, headers: {} }
  if (form) opts.body = form
  else if (body !== undefined) {
    opts.headers['Content-Type'] = 'application/json'
    opts.body = JSON.stringify(body)
  }
  let res
  try {
    res = await fetch(BASE + path, opts)
  } catch {
    throw new ApiError('Cannot reach the DocuShield API. Is the backend running on port 5000?', 'network', 0)
  }
  let data = null
  try {
    data = await res.json()
  } catch {
    /* non-JSON response */
  }
  if (!res.ok) throw new ApiError(data?.error || `Request failed (${res.status})`, data?.code, res.status)
  return data
}

const qs = (params) => {
  const p = new URLSearchParams()
  Object.entries(params || {}).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== '') p.set(k, v)
  })
  const s = p.toString()
  return s ? `?${s}` : ''
}

export const api = {
  health: () => request('/health'),
  modelInfo: () => request('/model/info'),
  uploadDocument: (file, uploadedBy) => {
    const form = new FormData()
    form.append('file', file)
    if (uploadedBy) form.append('uploaded_by', uploadedBy)
    return request('/documents/upload', { method: 'POST', form })
  },
  analyzeDocument: (id) => request('/documents/analyze', { method: 'POST', body: { document_id: id } }),
  listDocuments: (params) => request(`/documents${qs(params)}`),
  getDocument: (id) => request(`/documents/${id}`),
  deleteDocument: (id) => request(`/documents/${id}`, { method: 'DELETE' }),
  dashboardStats: () => request('/dashboard/stats'),
  dashboardCharts: (days = 14) => request(`/dashboard/charts${qs({ days })}`),
  reviews: () => request('/reviews'),
  saveReview: (id, payload) => request(`/reviews/${id}`, { method: 'POST', body: payload }),
  getSettings: () => request('/settings'),
  updateSettings: (payload) => request('/settings', { method: 'PUT', body: payload }),
}
