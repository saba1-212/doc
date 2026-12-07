import { LogOut, Menu } from 'lucide-react'
import { useApi } from '../hooks/useApi.js'
import { useProfile } from '../hooks/useProfile.js'
import { api } from '../services/api.js'

export default function Topbar({ onMenu }) {
  const { setProfile } = useProfile()
  const { data, error } = useApi(() => api.health(), [])
  const healthy = data?.status === 'ok' && !error
  return (
    <header className="flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:px-8">
      <button className="rounded p-1 text-slate-600 lg:hidden" onClick={onMenu} aria-label="Open navigation">
        <Menu size={20} />
      </button>
      <p className="hidden text-xs text-slate-500 sm:block">
        AI output is preliminary and requires human verification. Not legal advice.
      </p>
      <div className="flex items-center gap-4">
        <span className="flex items-center gap-1.5 text-xs text-slate-500" title={data ? `Model ${data.model_version}` : ''}>
          <span className={`h-2 w-2 rounded-full ${healthy ? 'bg-emerald-500' : 'bg-red-500'}`} />
          {healthy ? 'API online' : 'API offline'}
        </span>
        <button
          className="flex items-center gap-1 text-xs text-slate-500 hover:text-slate-800"
          onClick={() => setProfile(null)}
          title="Clear local display name"
        >
          <LogOut size={14} /> Switch profile
        </button>
      </div>
    </header>
  )
}
