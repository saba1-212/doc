import { Link } from 'react-router-dom'
import { ArrowDown, ArrowUp, Trash2 } from 'lucide-react'
import RiskBadge, { ReviewBadge } from './RiskBadge.jsx'
import { dateTime, fileSize, pct } from '../utils/format.js'

function SortHeader({ label, field, sort, order, onSort }) {
  const active = sort === field
  return (
    <button className="inline-flex items-center gap-1 hover:text-slate-800" onClick={() => onSort(field)}>
      {label}
      {active && (order === 'asc' ? <ArrowUp size={12} /> : <ArrowDown size={12} />)}
    </button>
  )
}

export default function DocumentTable({ items, sort, order, onSort, onDelete }) {
  const sh = { sort, order, onSort }
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead className="border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
          <tr>
            <th className="py-3 pr-4">{onSort ? <SortHeader label="Document" field="name" {...sh} /> : 'Document'}</th>
            <th className="py-3 pr-4">Type</th>
            <th className="py-3 pr-4">{onSort ? <SortHeader label="AI risk" field="risk" {...sh} /> : 'AI risk'}</th>
            <th className="py-3 pr-4">Final</th>
            <th className="py-3 pr-4">{onSort ? <SortHeader label="Confidence" field="confidence" {...sh} /> : 'Confidence'}</th>
            <th className="py-3 pr-4">Review</th>
            <th className="py-3 pr-4">{onSort ? <SortHeader label="Uploaded" field="created_at" {...sh} /> : 'Uploaded'}</th>
            {onDelete && <th className="py-3" />}
          </tr>
        </thead>
        <tbody className="divide-y divide-slate-100">
          {items.map((d) => (
            <tr key={d.id} className="hover:bg-slate-50">
              <td className="py-3 pr-4">
                <Link to={`/documents/${d.id}`} className="font-medium text-slate-800 hover:text-brand-600">
                  {d.original_name}
                </Link>
                <div className="text-xs text-slate-400">{fileSize(d.file_size)} · {d.word_count} words</div>
              </td>
              <td className="py-3 pr-4 uppercase text-slate-500">{d.file_type}</td>
              <td className="py-3 pr-4"><RiskBadge risk={d.predicted_risk} /></td>
              <td className="py-3 pr-4">{d.final_risk ? <RiskBadge risk={d.final_risk} /> : <span className="text-slate-300">—</span>}</td>
              <td className="py-3 pr-4 text-slate-600">{pct(d.confidence)}</td>
              <td className="py-3 pr-4"><ReviewBadge status={d.review_status} /></td>
              <td className="py-3 pr-4 text-xs text-slate-500">{dateTime(d.created_at)}</td>
              {onDelete && (
                <td className="py-3 text-right">
                  <button onClick={() => onDelete(d)} className="rounded p-1.5 text-slate-400 hover:bg-red-50 hover:text-red-600" aria-label={`Delete ${d.original_name}`}>
                    <Trash2 size={16} />
                  </button>
                </td>
              )}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
