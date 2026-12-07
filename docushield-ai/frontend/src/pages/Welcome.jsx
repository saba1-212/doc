import { useState } from 'react'
import { motion } from 'framer-motion'
import { ShieldCheck } from 'lucide-react'
import { useProfile } from '../hooks/useProfile.js'

export default function Welcome() {
  const { setProfile } = useProfile()
  const [name, setName] = useState('')
  const [workspace, setWorkspace] = useState('')
  const submit = (e) => {
    e.preventDefault()
    if (!name.trim()) return
    setProfile({ name: name.trim().slice(0, 60), workspace: workspace.trim().slice(0, 60) || 'Project workspace' })
  }
  return (
    <div className="flex min-h-screen items-center justify-center bg-gradient-to-br from-brand-950 via-brand-900 to-brand-700 p-4">
      <motion.form
        onSubmit={submit}
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        className="card w-full max-w-md p-8"
      >
        <div className="mb-6 flex items-center gap-3">
          <div className="rounded-xl bg-brand-600 p-2.5 text-white">
            <ShieldCheck size={26} />
          </div>
          <div>
            <h1 className="text-xl font-bold text-slate-900">DocuShield AI</h1>
            <p className="text-sm text-slate-500">Document risk &amp; compliance classifier</p>
          </div>
        </div>
        <p className="mb-5 text-sm text-slate-600">
          Upload PDF, DOCX or TXT documents, get a Low / Medium / High risk estimate with explanations and policy
          alerts, and route uncertain cases to human review.
        </p>
        <label className="label" htmlFor="name">Display name</label>
        <input id="name" className="input mb-4" value={name} onChange={(e) => setName(e.target.value)} placeholder="e.g. Saba" autoFocus />
        <label className="label" htmlFor="ws">Workspace (optional)</label>
        <input id="ws" className="input mb-6" value={workspace} onChange={(e) => setWorkspace(e.target.value)} placeholder="Project workspace" />
        <button className="btn-primary w-full" disabled={!name.trim()}>Continue</button>
        <p className="mt-4 text-center text-xs text-slate-400">
          This is a local display name stored in your browser. It is not an account or secure sign-in.
        </p>
      </motion.form>
    </div>
  )
}
