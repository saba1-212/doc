import { NavLink } from 'react-router-dom'
import { ClipboardCheck, FileSearch, History, LayoutDashboard, Settings } from 'lucide-react'
import { useProfile } from '../hooks/useProfile.js'

const NAV = [
  { to: '/dashboard', label: 'Dashboard', icon: LayoutDashboard },
  { to: '/analyze', label: 'Analyze Document', icon: FileSearch },
  { to: '/review', label: 'Manual Review', icon: ClipboardCheck },
  { to: '/history', label: 'Document History', icon: History },
  { to: '/settings', label: 'Settings', icon: Settings },
]

export default function Sidebar({ pendingCount, onNavigate }) {
  const { profile } = useProfile()
  return (
    <aside className="flex h-full w-60 flex-col bg-brand-950 text-brand-100">
      <div className="flex items-center gap-3 px-5 py-6">
        <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-500 text-lg font-bold text-white">D</div>
        <div>
          <p className="font-semibold leading-tight text-white">DocuShield</p>
          <p className="text-xs text-brand-300">AI</p>
        </div>
      </div>
      <nav className="flex-1 space-y-1 px-3">
        {NAV.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={onNavigate}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-lg px-3 py-2.5 text-sm transition ${
                isActive ? 'bg-brand-700 font-semibold text-white' : 'hover:bg-brand-900 hover:text-white'
              }`
            }
          >
            <Icon size={17} />
            <span className="flex-1">{label}</span>
            {to === '/review' && pendingCount > 0 && (
              <span className="rounded-full bg-amber-400 px-2 text-xs font-bold text-amber-950">{pendingCount}</span>
            )}
          </NavLink>
        ))}
      </nav>
      <div className="border-t border-brand-900 px-5 py-4">
        <p className="text-[10px] font-semibold uppercase tracking-wider text-brand-400">Local profile</p>
        <p className="truncate text-sm text-white">{profile?.name}</p>
        <p className="truncate text-xs text-brand-300">{profile?.workspace || 'Project workspace'}</p>
      </div>
    </aside>
  )
}
