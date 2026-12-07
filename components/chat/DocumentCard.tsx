'use client'

import { useRef, useState } from 'react'
import { extractTextFromFile } from '@/lib/client/file-text'

interface Props {
  onAnalyze: (text: string) => void
  onClose:   () => void
  disabled?: boolean
}

// כרטיס "נתח מסמך רשמי" — העלאת PDF/TXT או הדבקת טקסט חופשי
export default function DocumentCard({ onAnalyze, onClose, disabled }: Props) {
  const [text, setText]           = useState('')
  const [uploadLabel, setLabel]   = useState('לחץ להעלאת קובץ (PDF/TXT)')
  const [uploading, setUploading] = useState(false)
  const [error, setError]         = useState<string | null>(null)
  const fileRef  = useRef<HTMLInputElement>(null)
  const areaRef  = useRef<HTMLTextAreaElement>(null)

  const handleFile = async (file: File) => {
    setUploading(true)
    setError(null)
    setLabel('טוען קובץ...')
    try {
      const extracted = await extractTextFromFile(file)
      setText(extracted)
      setLabel(`קובץ נטען: ${file.name}`)
      areaRef.current?.focus()
    } catch (e) {
      setError((e as Error).message)
      setLabel('שגיאה בטעינה. נסה שוב.')
    } finally {
      setUploading(false)
      if (fileRef.current) fileRef.current.value = ''
    }
  }

  const submit = () => {
    const t = text.trim()
    if (!t || disabled) return
    onAnalyze(t)
    setText('')
  }

  return (
    <div className="animate-fade-slide-in mx-auto mb-6 w-full max-w-xl rounded-xl border border-teal-500/30
                    p-6 md:p-8 backdrop-blur-md shadow-lg"
         style={{ background: 'linear-gradient(135deg, rgba(15,23,42,0.85), rgba(30,41,59,0.85))' }}>
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-2xl font-bold text-cyan-100">נתח מסמך רשמי</h2>
        <button onClick={onClose} aria-label="סגור" className="text-slate-500 hover:text-slate-300 text-2xl leading-none">×</button>
      </div>

      <input ref={fileRef} type="file" accept=".pdf,.txt" className="hidden"
             onChange={e => { const f = e.target.files?.[0]; if (f) handleFile(f) }} />
      <button
        onClick={() => fileRef.current?.click()}
        disabled={uploading}
        className="w-full mb-4 border-2 border-dashed border-teal-500/30 hover:border-teal-500/60 hover:bg-teal-500/10
                   text-teal-300 py-4 rounded-xl flex flex-col items-center justify-center gap-2 transition-all disabled:opacity-60"
      >
        <svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" /><polyline points="17 8 12 3 7 8" /><line x1="12" y1="3" x2="12" y2="15" />
        </svg>
        <span className="text-sm">{uploadLabel}</span>
      </button>

      {error && <p className="mb-3 text-sm text-rose-400">{error}</p>}

      <textarea
        ref={areaRef}
        rows={5}
        value={text}
        onChange={e => setText(e.target.value)}
        placeholder="הדבק כאן את תוכן המכתב, השומה או ההחלטה..."
        className="w-full p-3 border border-slate-600 bg-slate-800 text-slate-200 rounded-lg
                   focus:outline-none focus:ring-2 focus:ring-cyan-500 focus:border-transparent transition"
      />
      {text && (
        <p className="mt-1 text-xs text-slate-500">{text.length.toLocaleString('he-IL')} תווים</p>
      )}

      <button
        onClick={submit}
        disabled={disabled || uploading || !text.trim()}
        className="mt-6 w-full bg-teal-500 hover:bg-teal-600 text-teal-950 font-bold py-3 px-6 rounded-lg text-lg
                   flex items-center justify-center gap-2 transition disabled:opacity-40 disabled:cursor-not-allowed"
      >
        נתח מסמך ✨
      </button>
    </div>
  )
}
