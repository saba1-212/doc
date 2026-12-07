import { useEffect, useState } from 'react'
import { Cpu, FileType, SlidersHorizontal } from 'lucide-react'
import PageHeader from '../components/PageHeader.jsx'
import Loader, { ErrorBox } from '../components/Loader.jsx'
import { useToast } from '../components/Toast.jsx'
import { useApi } from '../hooks/useApi.js'
import { api } from '../services/api.js'
import { pct } from '../utils/format.js'

export default function Settings() {
  const notify = useToast()
  const settings = useApi(() => api.getSettings(), [])
  const model = useApi(() => api.modelInfo(), [])
  const [threshold, setThreshold] = useState(0.8)
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    if (settings.data) setThreshold(settings.data.confidence_threshold)
  }, [settings.data])

  if (settings.loading) return <Loader />
  if (settings.error) return <ErrorBox error={settings.error} onRetry={settings.reload} />
  const s = settings.data
  const [min, max] = s.threshold_bounds
  const m = model.data

  const save = async () => {
    setSaving(true)
    try {
      await api.updateSettings({ confidence_threshold: Number(threshold) })
      notify('Threshold saved. It applies to future analyses.', 'success')
      settings.reload()
    } catch (e) {
      notify(e.message, 'error')
    } finally {
      setSaving(false)
    }
  }

  return (
    <>
      <PageHeader title="Settings" subtitle="Review-routing threshold, supported files and model information." />
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="card card-pad">
          <h2 className="h-section mb-1 flex items-center gap-2"><SlidersHorizontal size={18} /> Confidence threshold</h2>
          <p className="mb-5 text-sm text-slate-500">
            Results below this confidence are sent to manual review. High-risk results are always reviewed regardless of confidence.
          </p>
          <div className="flex items-center gap-4">
            <input type="range" min={min} max={max} step={0.01} value={threshold} onChange={(e) => setThreshold(e.target.value)} className="flex-1 accent-brand-600" aria-label="Confidence threshold" />
            <span className="w-16 text-right text-lg font-bold text-slate-800">{pct(Number(threshold))}</span>
          </div>
          <div className="mt-1 flex justify-between text-xs text-slate-400"><span>{pct(min)}</span><span>default {pct(s.default_threshold)}</span><span>{pct(max)}</span></div>
          <div className="mt-5 flex gap-2">
            <button className="btn-primary" onClick={save} disabled={saving || Number(threshold) === s.confidence_threshold}>Save threshold</button>
            <button className="btn-secondary" onClick={() => setThreshold(s.default_threshold)}>Reset to default</button>
          </div>
          <p className="mt-3 text-xs text-slate-500">Changing the threshold does not re-evaluate earlier records; use Re-analyze on a document to apply it.</p>
        </div>

        <div className="card card-pad">
          <h2 className="h-section mb-4 flex items-center gap-2"><FileType size={18} /> Supported files</h2>
          <div className="mb-4 flex gap-2">
            {s.supported_file_types.map((t) => (
              <span key={t} className="rounded-lg bg-brand-50 px-3 py-1.5 text-sm font-semibold uppercase text-brand-700">{t}</span>
            ))}
          </div>
          <dl className="grid grid-cols-2 gap-y-2 text-sm">
            <dt className="text-slate-500">Max upload size</dt><dd className="text-slate-800">{s.max_upload_mb} MB</dd>
            <dt className="text-slate-500">Minimum text</dt><dd className="text-slate-800">{s.min_text_chars} chars / {s.min_text_words} words</dd>
            <dt className="text-slate-500">Scanned PDFs (OCR)</dt><dd className="text-slate-800">Not supported</dd>
            <dt className="text-slate-500">Validation</dt><dd className="text-slate-800">Extension, MIME type, signature, size</dd>
          </dl>
        </div>

        <div className="card card-pad lg:col-span-2">
          <h2 className="h-section mb-4 flex items-center gap-2"><Cpu size={18} /> Model information</h2>
          {model.loading && <Loader />}
          <ErrorBox error={model.error} />
          {m && (
            <div className="grid gap-6 md:grid-cols-2">
              <dl className="grid grid-cols-2 gap-y-2 text-sm">
                <dt className="text-slate-500">Algorithm</dt><dd className="text-slate-800">{m.algorithm}</dd>
                <dt className="text-slate-500">Version</dt><dd className="font-mono text-slate-800">{m.model_version}</dd>
                <dt className="text-slate-500">Training samples</dt><dd className="text-slate-800">{m.n_samples} ({Object.entries(m.class_counts).map(([k, v]) => `${k} ${v}`).join(', ')})</dd>
                <dt className="text-slate-500">Vocabulary size</dt><dd className="text-slate-800">{m.n_features}</dd>
                <dt className="text-slate-500">Hold-out accuracy</dt><dd className="text-slate-800">{pct(m.holdout.accuracy, 1)} on {m.holdout.test_size} records</dd>
              </dl>
              <div>
                <table className="w-full text-sm">
                  <thead className="text-xs uppercase text-slate-500"><tr><th className="text-left">Class</th><th>Precision</th><th>Recall</th><th>F1</th></tr></thead>
                  <tbody>
                    {Object.entries(m.holdout.per_class).map(([k, v]) => (
                      <tr key={k} className="text-center"><td className="py-1 text-left">{k}</td><td>{v.precision.toFixed(2)}</td><td>{v.recall.toFixed(2)}</td><td>{v['f1-score'].toFixed(2)}</td></tr>
                    ))}
                  </tbody>
                </table>
                <ul className="mt-3 list-disc pl-5 text-xs text-amber-700">
                  {m.notes.map((n) => <li key={n}>{n}</li>)}
                </ul>
              </div>
            </div>
          )}
        </div>
      </div>
    </>
  )
}
