import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { Search } from 'lucide-react'
import PageHeader from '../components/PageHeader.jsx'
import Loader, { ErrorBox } from '../components/Loader.jsx'
import EmptyState from '../components/EmptyState.jsx'
import DocumentTable from '../components/DocumentTable.jsx'
import Modal from '../components/Modal.jsx'
import { useToast } from '../components/Toast.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'

const PAGE_SIZE = 10

export default function History() {
  const notify = useToast()
  const [searchInput, setSearchInput] = useState('')
  const [filters, setFilters] = useState({ search: '', risk: '', review_status: '', date_from: '', date_to: '' })
  const [sort, setSort] = useState({ sort: 'created_at', order: 'desc' })
  const [page, setPage] = useState(1)
  const [toDelete, setToDelete] = useState(null)

  // debounce the search box
  useEffect(() => {
    const t = setTimeout(() => { setFilters((f) => ({ ...f, search: searchInput })); setPage(1) }, 300)
    return () => clearTimeout(t)
  }, [searchInput])

  const { data, error, loading, reload } = useApi(
    () => api.listDocuments({ ...filters, ...sort, page, page_size: PAGE_SIZE }),
    [filters, sort, page],
  )

  const setFilter = (k, v) => { setFilters((f) => ({ ...f, [k]: v })); setPage(1) }
  const onSort = (field) =>
    setSort((s) => ({ sort: field, order: s.sort === field && s.order === 'desc' ? 'asc' : 'desc' }))

  const confirmDelete = async () => {
    try {
      await api.deleteDocument(toDelete.id)
      notify(`Deleted ${toDelete.original_name}.`, 'success')
      setToDelete(null)
      reload()
    } catch (e) {
      notify(e.message, 'error')
    }
  }

  return (
    <>
      <PageHeader title="Document History" subtitle="Search, filter and manage previously analyzed documents." />
      <div className="card card-pad mb-4">
        <div className="grid gap-3 md:grid-cols-6">
          <div className="relative md:col-span-2">
            <Search size={16} className="absolute left-3 top-2.5 text-slate-400" />
            <input className="input pl-9" placeholder="Search name or content…" value={searchInput} onChange={(e) => setSearchInput(e.target.value)} />
          </div>
          <select className="input" value={filters.risk} onChange={(e) => setFilter('risk', e.target.value)} aria-label="Risk filter">
            <option value="">All risk levels</option>
            <option>Low</option><option>Medium</option><option>High</option>
          </select>
          <select className="input" value={filters.review_status} onChange={(e) => setFilter('review_status', e.target.value)} aria-label="Review status filter">
            <option value="">Any review status</option>
            <option value="pending">Pending</option>
            <option value="reviewed">Reviewed</option>
            <option value="not_required">Not required</option>
            <option value="unanalyzed">Not analyzed</option>
          </select>
          <input type="date" className="input" value={filters.date_from} onChange={(e) => setFilter('date_from', e.target.value)} aria-label="From date" />
          <input type="date" className="input" value={filters.date_to} onChange={(e) => setFilter('date_to', e.target.value)} aria-label="To date" />
        </div>
      </div>

      <div className="card card-pad">
        <ErrorBox error={error} onRetry={reload} />
        {loading && !data && <Loader />}
        {data && data.items.length === 0 && (
          <EmptyState title="No documents found" message="Try adjusting the filters, or analyze a new document." action={<Link to="/analyze" className="btn-primary">Analyze document</Link>} />
        )}
        {data && data.items.length > 0 && (
          <>
            <DocumentTable items={data.items} sort={sort.sort} order={sort.order} onSort={onSort} onDelete={setToDelete} />
            <div className="mt-4 flex items-center justify-between text-sm text-slate-500">
              <span>{data.total} document(s)</span>
              <div className="flex items-center gap-2">
                <button className="btn-secondary px-3 py-1" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</button>
                <span>Page {data.page} of {Math.max(data.pages, 1)}</span>
                <button className="btn-secondary px-3 py-1" disabled={page >= data.pages} onClick={() => setPage((p) => p + 1)}>Next</button>
              </div>
            </div>
          </>
        )}
      </div>

      <Modal
        open={!!toDelete}
        title="Delete document?"
        onClose={() => setToDelete(null)}
        footer={<><button className="btn-secondary" onClick={() => setToDelete(null)}>Cancel</button><button className="btn-danger" onClick={confirmDelete}>Delete</button></>}
      >
        <p className="text-sm text-slate-600">This permanently removes <strong>{toDelete?.original_name}</strong>, its analysis and any review decision.</p>
      </Modal>
    </>
  )
}
