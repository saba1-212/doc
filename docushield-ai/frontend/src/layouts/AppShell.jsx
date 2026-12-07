import { useCallback, useEffect, useState } from 'react'
import { Outlet, useLocation } from 'react-router-dom'
import Sidebar from './Sidebar.jsx'
import Topbar from './Topbar.jsx'
import { api } from '../services/api.js'

export default function AppShell() {
  const [open, setOpen] = useState(false)
  const [pending, setPending] = useState(0)
  const location = useLocation()

  const refreshPending = useCallback(() => {
    api.dashboardStats().then((s) => setPending(s.pending_review)).catch(() => {})
  }, [])
  useEffect(refreshPending, [location.pathname, refreshPending])

  return (
    <div className="flex h-screen overflow-hidden">
      <div className="hidden lg:block">
        <Sidebar pendingCount={pending} />
      </div>
      {open && (
        <div className="fixed inset-0 z-30 flex lg:hidden" onClick={() => setOpen(false)}>
          <div onClick={(e) => e.stopPropagation()}>
            <Sidebar pendingCount={pending} onNavigate={() => setOpen(false)} />
          </div>
          <div className="flex-1 bg-slate-900/40" />
        </div>
      )}
      <div className="flex flex-1 flex-col overflow-hidden">
        <Topbar onMenu={() => setOpen(true)} />
        <main className="flex-1 overflow-y-auto px-4 py-6 lg:px-8">
          <div className="mx-auto max-w-6xl">
            <Outlet context={{ refreshPending }} />
          </div>
        </main>
      </div>
    </div>
  )
}
