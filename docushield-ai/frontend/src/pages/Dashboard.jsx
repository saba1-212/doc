import { Link } from 'react-router-dom'
import { AlertTriangle, ClipboardCheck, FileText, Gauge, Upload } from 'lucide-react'
import PageHeader from '../components/PageHeader.jsx'
import StatCard from '../components/StatCard.jsx'
import Loader, { ErrorBox } from '../components/Loader.jsx'
import EmptyState from '../components/EmptyState.jsx'
import RiskBadge, { ReviewBadge } from '../components/RiskBadge.jsx'
import { RiskPie, SimpleBar, TimelineChart } from '../components/Charts.jsx'
import { useApi } from '../hooks/useApi.js'
import { useProfile } from '../hooks/useProfile.js'
import { api } from '../services/api.js'
import { pct, RISK_COLORS } from '../utils/format.js'

function RiskDistribution({ stats }) {
  const total = Math.max(stats.analyzed, 1)
  return (
    <div className="space-y-4">
      {['Low', 'Medium', 'High'].map((k) => {
        const v = stats[k.toLowerCase()]
        return (
          <div key={k} className="flex items-center gap-3 text-sm">
            <span className="w-16 text-slate-600">{k}</span>
            <div className="h-2.5 flex-1 rounded-full bg-slate-100">
              <div className="h-2.5 rounded-full" style={{ width: `${(v / total) * 100}%`, background: RISK_COLORS[k] }} />
            </div>
            <span className="w-8 text-right font-semibold text-slate-700">{v}</span>
          </div>
        )
      })}
    </div>
  )
}

export default function Dashboard() {
  const { profile } = useProfile()
  const stats = useApi(() => api.dashboardStats(), [])
  const charts = useApi(() => api.dashboardCharts(14), [])

  if (stats.loading) return <Loader />
  if (stats.error) return <ErrorBox error={stats.error} onRetry={stats.reload} />
  const s = stats.data
  const c = charts.data

  return (
    <>
      <PageHeader
        title="Dashboard"
        subtitle={`Welcome back, ${profile?.name}. Overview of analyzed documents, risk distribution and recent activity.`}
        actions={<Link to="/analyze" className="btn-primary"><Upload size={16} /> Analyze document</Link>}
      />
      <div className="grid grid-cols-2 gap-4 lg:grid-cols-4">
        <StatCard label="Documents analyzed" value={s.analyzed} hint={`+${s.this_week} uploaded this week`} icon={FileText} />
        <StatCard label="High risk" value={s.high} hint="Always routed to review" icon={AlertTriangle} tone="red" />
        <StatCard label="Pending review" value={s.pending_review} hint={`${s.reviewed} reviewed · ${s.overrides} overridden`} icon={ClipboardCheck} tone="amber" />
        <StatCard label="Avg. confidence" value={pct(s.avg_confidence, 1)} hint="Uncalibrated model estimate" icon={Gauge} tone="slate" />
      </div>

      {s.analyzed === 0 ? (
        <div className="card mt-6">
          <EmptyState
            title="No documents analyzed yet"
            message="Upload a PDF, DOCX or TXT file to see risk predictions, explanations and charts here."
            action={<Link to="/analyze" className="btn-primary">Analyze your first document</Link>}
          />
        </div>
      ) : (
        <>
          <div className="mt-6 grid gap-6 lg:grid-cols-2">
            <div className="card card-pad">
              <h2 className="h-section mb-4">Risk distribution</h2>
              <RiskDistribution stats={s} />
              <RiskPie low={s.low} medium={s.medium} high={s.high} />
            </div>
            <div className="card card-pad">
              <h2 className="h-section mb-4">Recent assessments</h2>
              <ul className="divide-y divide-slate-100">
                {s.recent.map((d) => (
                  <li key={d.id} className="flex items-center justify-between py-3">
                    <div className="min-w-0">
                      <Link to={`/documents/${d.id}`} className="block truncate text-sm font-medium text-slate-800 hover:text-brand-600">
                        {d.original_name}
                      </Link>
                      <p className="text-xs text-slate-400">Confidence {pct(d.confidence)}</p>
                    </div>
                    <div className="flex items-center gap-2">
                      <RiskBadge risk={d.final_risk || d.predicted_risk} />
                      <ReviewBadge status={d.review_status} />
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
          {c && (
            <div className="mt-6 grid gap-6 lg:grid-cols-2">
              <div className="card card-pad">
                <h2 className="h-section mb-4">Analyses in the last 14 days</h2>
                <TimelineChart data={c.timeline} />
              </div>
              <div className="card card-pad">
                <h2 className="h-section mb-4">Confidence distribution</h2>
                <SimpleBar data={c.confidence_histogram} x="range" y="count" />
              </div>
              <div className="card card-pad lg:col-span-2">
                <h2 className="h-section mb-4">Most frequent policy alerts</h2>
                {c.top_alerts.length ? (
                  <SimpleBar data={c.top_alerts} x="alert" y="count" color="#d99a32" layout="vertical" height={Math.max(160, c.top_alerts.length * 36)} />
                ) : (
                  <p className="text-sm text-slate-500">No policy alerts have been raised yet.</p>
                )}
              </div>
            </div>
          )}
        </>
      )}
    </>
  )
}
