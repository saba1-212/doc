import { useRef, useState } from 'react'
import { useNavigate, useOutletContext } from 'react-router-dom'
import { motion } from 'framer-motion'
import { CheckCircle2, FileText, Loader2, UploadCloud, X } from 'lucide-react'
import PageHeader from '../components/PageHeader.jsx'
import { useToast } from '../components/Toast.jsx'
import { useProfile } from '../hooks/useProfile.js'
import { api } from '../services/api.js'
import { fileSize } from '../utils/format.js'

const STEPS = ['Text extraction', 'Preprocessing', 'Risk classification', 'Explanation & alerts', 'Review routing']
const ACCEPT = '.pdf,.docx,.txt'

export default function Analyze() {
  const inputRef = useRef(null)
  const navigate = useNavigate()
  const notify = useToast()
  const { profile } = useProfile()
  const { refreshPending } = useOutletContext() || {}
  const [file, setFile] = useState(null)
  const [drag, setDrag] = useState(false)
  const [uploaded, setUploaded] = useState(null)
  const [busy, setBusy] = useState(null) // 'upload' | 'analyze'
  const [step, setStep] = useState(-1)
  const [error, setError] = useState(null)

  const pick = (f) => {
    if (!f) return
    const ext = f.name.split('.').pop().toLowerCase()
    if (!['pdf', 'docx', 'txt'].includes(ext)) {
      setError('Unsupported file type. Please choose a PDF, DOCX or TXT file.')
      return
    }
    setFile(f)
    setUploaded(null)
    setError(null)
    setStep(-1)
  }

  const reset = () => {
    setFile(null)
    setUploaded(null)
    setError(null)
    setStep(-1)
    if (inputRef.current) inputRef.current.value = ''
  }

  const upload = async () => {
    setBusy('upload')
    setError(null)
    setStep(0)
    try {
      const res = await api.uploadDocument(file, profile?.name)
      setUploaded(res.document)
      setStep(1)
      notify('Text extracted successfully.', 'success')
    } catch (e) {
      setError(e.message)
      setStep(-1)
    } finally {
      setBusy(null)
    }
  }

  const analyze = async () => {
    setBusy('analyze')
    setError(null)
    // Animate the pipeline steps while the request runs.
    let s = 1
    const timer = setInterval(() => setStep((s = Math.min(s + 1, 4))), 350)
    try {
      const res = await api.analyzeDocument(uploaded.id)
      clearInterval(timer)
      setStep(5)
      refreshPending?.()
      const a = res.analysis
      notify(
        a.review_required ? `${a.predicted_risk} risk: sent to manual review.` : `${a.predicted_risk} risk: analysis complete.`,
        a.review_required ? 'info' : 'success',
      )
      setTimeout(() => navigate(`/documents/${a.id}`), 500)
    } catch (e) {
      clearInterval(timer)
      setError(e.message)
      setStep(1)
    } finally {
      setBusy(null)
    }
  }

  return (
    <>
      <PageHeader title="Analyze Document" subtitle="Upload and classify PDF, DOCX or TXT documents." />

      <div className="card card-pad">
        <h2 className="h-section mb-4">Upload a document for analysis</h2>
        {!file ? (
          <div
            onDragOver={(e) => { e.preventDefault(); setDrag(true) }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); pick(e.dataTransfer.files?.[0]) }}
            onClick={() => inputRef.current?.click()}
            className={`flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed px-6 py-12 text-center transition ${
              drag ? 'border-brand-500 bg-brand-50' : 'border-brand-200 bg-brand-50/40 hover:bg-brand-50'
            }`}
          >
            <UploadCloud className="mb-3 text-brand-500" size={36} />
            <p className="font-semibold text-brand-800">Drop PDF, DOCX or TXT files here</p>
            <p className="mt-1 text-xs text-slate-500">or browse files · Maximum file size: 10 MB</p>
          </div>
        ) : (
          <div className="flex items-center gap-4 rounded-xl border border-slate-200 p-4">
            <FileText className="text-brand-600" size={28} />
            <div className="min-w-0 flex-1">
              <p className="truncate font-medium text-slate-800">{file.name}</p>
              <p className="text-xs text-slate-500">{fileSize(file.size)}</p>
            </div>
            {!uploaded && (
              <button className="btn-primary" onClick={upload} disabled={!!busy}>
                {busy === 'upload' ? <Loader2 className="animate-spin" size={16} /> : <UploadCloud size={16} />}
                Upload &amp; extract
              </button>
            )}
            {uploaded && (
              <button className="btn-primary" onClick={analyze} disabled={!!busy}>
                {busy === 'analyze' && <Loader2 className="animate-spin" size={16} />}
                Run analysis
              </button>
            )}
            <button className="btn-secondary" onClick={reset} disabled={!!busy} aria-label="Remove file">
              <X size={16} />
            </button>
          </div>
        )}
        <input ref={inputRef} type="file" accept={ACCEPT} hidden onChange={(e) => pick(e.target.files?.[0])} />
        {error && <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-red-700">{error}</div>}
      </div>

      <div className="card card-pad mt-6">
        <h2 className="h-section mb-6">Analysis workflow</h2>
        <div className="flex items-start">
          {STEPS.map((label, i) => {
            const done = step > i
            const active = step === i && busy
            return (
              <div key={label} className="flex flex-1 flex-col items-center text-center">
                <div className="flex w-full items-center">
                  <div className={`h-0.5 flex-1 ${i === 0 ? 'invisible' : done || step >= i ? 'bg-brand-400' : 'bg-slate-200'}`} />
                  <motion.div
                    animate={{ scale: active ? 1.12 : 1 }}
                    className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-full border-2 text-sm font-semibold ${
                      done ? 'border-brand-500 bg-brand-500 text-white' : active ? 'border-brand-500 bg-brand-50 text-brand-700' : 'border-brand-200 bg-brand-50 text-brand-700'
                    }`}
                  >
                    {done ? <CheckCircle2 size={18} /> : active ? <Loader2 className="animate-spin" size={16} /> : i + 1}
                  </motion.div>
                  <div className={`h-0.5 flex-1 ${i === STEPS.length - 1 ? 'invisible' : done ? 'bg-brand-400' : 'bg-slate-200'}`} />
                </div>
                <p className="mt-2 px-1 text-xs font-medium text-slate-600">{label}</p>
              </div>
            )
          })}
        </div>
      </div>

      {uploaded && (
        <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="card card-pad mt-6">
          <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
            <h2 className="h-section">Extracted text preview</h2>
            <p className="text-xs text-slate-500">
              {uploaded.word_count} words · {uploaded.char_count} characters
              {uploaded.page_count ? ` · ${uploaded.page_count} page(s)` : ''}
            </p>
          </div>
          <pre className="max-h-72 overflow-y-auto whitespace-pre-wrap rounded-lg bg-slate-50 p-4 font-sans text-sm text-slate-700">
            {uploaded.preview}
            {uploaded.char_count > uploaded.preview.length && '…'}
          </pre>
        </motion.div>
      )}
    </>
  )
}
