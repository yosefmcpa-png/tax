'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { marked } from 'marked'
import isomorphicDompurify from 'isomorphic-dompurify'
import { Source, ActionType } from '@/types'
import ActionMenu from './ActionMenu'
import { streamAgent } from '@/lib/client/agent-stream'

interface Props {
  title:      string
  text:       string
  sources:    Source[]
  isLoading?: boolean
  isError?:   boolean
  status?:    string
  context:    'case' | 'document'
  busy?:      boolean
  onClose:    () => void
  onAction:   (type: ActionType) => void
  onSimulate: () => void
}

interface QaItem { q: string; a: string; sources: Source[]; error?: boolean; pending?: boolean }

function renderMarkdown(text: string, sources: Source[]): string {
  const unique = [...new Map(sources.map(s => [s.uri, s])).values()]
  const withCitations = text.replace(/\[(\d+)\]/g, (match, num) => {
    const idx = parseInt(num, 10) - 1
    if (idx >= 0 && idx < unique.length) {
      const t = unique[idx].title.replace(/"/g, '&quot;')
      return ` <a href="${unique[idx].uri}" target="_blank" rel="noopener noreferrer" class="citation" title="${t}">[${num}]</a>`
    }
    return match
  })
  return isomorphicDompurify.sanitize(marked.parse(withCitations) as string, { ADD_ATTR: ['target', 'rel'] })
}

export default function AnalysisModal({
  title, text, sources, isLoading, isError, status, context, busy,
  onClose, onAction, onSimulate,
}: Props) {
  const [copied, setCopied]       = useState(false)
  const [qaOpen, setQaOpen]       = useState(false)
  const [qaText, setQaText]       = useState('')
  const [qaLog, setQaLog]         = useState<QaItem[]>([])
  const [speaking, setSpeaking]   = useState(false)
  const [ttsError, setTtsError]   = useState<string | null>(null)
  const contentRef = useRef<HTMLDivElement>(null)
  const qaLogRef   = useRef<HTMLDivElement>(null)
  const qaAbortRef = useRef<AbortController | null>(null)

  const qaLoading = qaLog.some(i => i.pending)
  const unique    = [...new Map(sources.map(s => [s.uri, s])).values()]

  // ── Text-to-speech (Web Speech API, ללא שרת) ──
  const stopSpeech = useCallback(() => {
    if (typeof window !== 'undefined' && 'speechSynthesis' in window) window.speechSynthesis.cancel()
    setSpeaking(false)
  }, [])

  const close = useCallback(() => {
    stopSpeech()
    qaAbortRef.current?.abort()
    onClose()
  }, [stopSpeech, onClose])

  useEffect(() => {
    const handler = (e: KeyboardEvent) => { if (e.key === 'Escape') close() }
    window.addEventListener('keydown', handler)
    return () => window.removeEventListener('keydown', handler)
  }, [close])

  // עצירת הקראה כשהתוכן מתחלף (פעולה חדשה) או כשהמודאל נסגר
  useEffect(() => { stopSpeech() }, [text, stopSpeech])
  useEffect(() => () => {
    if ('speechSynthesis' in window) window.speechSynthesis.cancel()
    qaAbortRef.current?.abort()
  }, [])

  useEffect(() => {
    qaLogRef.current?.scrollTo({ top: qaLogRef.current.scrollHeight })
  }, [qaLog])

  const toggleReadAloud = () => {
    setTtsError(null)
    if (speaking) { stopSpeech(); return }
    if (!('speechSynthesis' in window)) { setTtsError('הדפדפן אינו תומך בהקראה'); return }

    const plain = contentRef.current?.innerText?.trim()
    if (!plain) return

    const synth  = window.speechSynthesis
    const voices = synth.getVoices()
    const heVoice = voices.find(v => v.lang?.toLowerCase().startsWith('he') || v.lang?.toLowerCase().startsWith('iw'))

    // פיצול למשפטים — חלק מהדפדפנים קוטעים הקראות ארוכות
    const chunks = plain.match(/[^.!?\n]+[.!?\n]*/g)?.map(c => c.trim()).filter(Boolean) ?? [plain]
    synth.cancel()
    chunks.forEach((chunk, i) => {
      const u = new SpeechSynthesisUtterance(chunk)
      u.lang = 'he-IL'
      if (heVoice) u.voice = heVoice
      u.rate = 1
      if (i === chunks.length - 1) u.onend = () => setSpeaking(false)
      u.onerror = (e) => {
        if (e.error !== 'canceled' && e.error !== 'interrupted') setTtsError('שגיאה בהקראה')
        setSpeaking(false)
      }
      synth.speak(u)
    })
    setSpeaking(true)
    if (!heVoice && voices.length > 0) setTtsError('לא נמצא קול עברי במערכת — ההקראה עשויה להישמע לא תקינה')
  }

  const handleCopy = async () => {
    const plainText = contentRef.current?.innerText ?? text
    try {
      await navigator.clipboard.writeText(plainText)
    } catch {
      // fallback לדפדפנים ללא הרשאת clipboard
      const ta = document.createElement('textarea')
      ta.value = plainText
      ta.style.position = 'fixed'; ta.style.left = '-9999px'
      document.body.appendChild(ta); ta.select()
      document.execCommand('copy')
      document.body.removeChild(ta)
    }
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  const handlePrint = () => {
    const win = window.open('', '_blank')
    if (!win) return
    const sourcesHtml = unique.length
      ? `<h2>מקורות</h2><ol>${unique.map(s => `<li><a href="${s.uri}">${isomorphicDompurify.sanitize(s.title || s.uri)}</a></li>`).join('')}</ol>`
      : ''
    win.document.write(`
      <!DOCTYPE html><html lang="he" dir="rtl">
      <head><meta charset="UTF-8"><title>${isomorphicDompurify.sanitize(title)} - The Tax Solver</title>
      <link href="https://fonts.googleapis.com/css2?family=Assistant:wght@400;600;700&display=swap" rel="stylesheet">
      <style>
        body{font-family:'Assistant',sans-serif;direction:rtl;padding:2cm;color:#111;background:#fff;line-height:1.7;}
        h1,h2,h3{color:#111;margin-top:1.5em;margin-bottom:.5em;}
        h2{font-size:1.5rem;border-bottom:1px solid #ccc;padding-bottom:.3rem;}
        ul,ol{padding-right:1.5rem;}
        a{color:#000;text-decoration:none;}
        .citation{color:#555;font-size:.8em;vertical-align:super;}
        table{width:100%;border-collapse:collapse;margin:1rem 0;page-break-inside:avoid;}
        th,td{border:1px solid #ddd;padding:.5rem;text-align:right;}
        th{background:#f2f2f2;}
        pre,code{background:#f8f8f8;font-family:monospace;white-space:pre-wrap;}
        @media print{body{padding:1cm;}}
      </style></head>
      <body><h1>${isomorphicDompurify.sanitize(title)}</h1>${contentRef.current?.innerHTML ?? ''}${sourcesHtml}
      <p style="margin-top:2rem;font-size:.8rem;color:#666">הופק ע"י The Tax Solver · ${new Date().toLocaleDateString('he-IL')}</p>
      </body></html>
    `)
    win.document.close()
    win.focus()
    setTimeout(() => { try { win.print() } finally { setTimeout(() => win.close(), 100) } }, 500)
  }

  // ── Follow-up Q&A — זורם דרך אותו endpoint של הצ'אט (Supabase או standalone) ──
  const handleQaSubmit = async () => {
    const q = qaText.trim()
    if (!q || qaLoading) return
    setQaText('')

    const priorTurns = qaLog
      .filter(i => !i.error && !i.pending)
      .flatMap(i => [
        { role: 'user'  as const, content: i.q },
        { role: 'model' as const, content: i.a },
      ])

    setQaLog(prev => [...prev, { q, a: '', sources: [], pending: true }])
    const updateLast = (patch: Partial<QaItem>) =>
      setQaLog(prev => prev.map((item, i) => i === prev.length - 1 ? { ...item, ...patch } : item))

    qaAbortRef.current?.abort()
    qaAbortRef.current = new AbortController()

    try {
      const { text: answer, sources: qaSources } = await streamAgent({
        query: `[שאלה בהקשר לדוח "${title}"]: ${q}`,
        actionType: 'followup',
        history: [
          { role: 'user',  content: `להלן ${title} שהוכן עבורי.` },
          { role: 'model', content: text },
          ...priorTurns,
        ],
      }, {
        onText: (_c, full) => updateLast({ a: full }),
      }, qaAbortRef.current.signal)
      updateLast({ a: answer || 'לא התקבלה תשובה.', sources: qaSources, pending: false, error: !answer })
    } catch (err) {
      if ((err as { name?: string }).name === 'AbortError') return
      updateLast({ a: `שגיאה במענה: ${(err as Error).message}`, pending: false, error: true })
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: 'rgba(0,0,0,0.75)', backdropFilter: 'blur(6px)' }}
      onClick={e => { if (e.target === e.currentTarget) close() }}
    >
      <div className="animate-fade-slide-in relative w-full max-w-4xl max-h-[90vh] flex flex-col rounded-xl border border-teal-500/30 shadow-2xl overflow-hidden"
           style={{ background: 'rgba(10,15,30,0.98)' }}>

        {/* Header */}
        <div className="flex items-center justify-between px-6 py-4 border-b border-teal-500/30 flex-shrink-0"
             style={{ background: 'rgba(45,212,191,0.08)' }}>
          <h2 className={`text-lg font-bold ${isError ? 'text-rose-400' : 'text-cyan-300'}`}>{title}</h2>
          <button onClick={close} aria-label="סגור חלון"
                  className="text-slate-400 hover:text-slate-200 text-2xl leading-none transition">×</button>
        </div>

        {/* Body */}
        <div className="flex-grow overflow-y-auto px-6 py-5">
          {isLoading && !text && (
            <div className="flex flex-col items-center justify-center gap-3 p-8 text-slate-300">
              <svg className="animate-spin h-8 w-8 text-cyan-400" fill="none" viewBox="0 0 24 24">
                <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"/>
                <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"/>
              </svg>
              <p className="text-sm">{status || 'מעבד בקשה...'}</p>
            </div>
          )}

          <div ref={contentRef}
               className={`prose prose-invert max-w-none ${isError ? 'text-rose-400 font-semibold' : ''}`}
               dangerouslySetInnerHTML={{ __html: renderMarkdown(text, sources) }} />

          {isLoading && text && (
            <div className="mt-3 text-xs text-teal-400/80 animate-pulse">{status || 'כותב...'}</div>
          )}

          {unique.length > 0 && (
            <div className="mt-6 pt-4 border-t border-slate-700/50">
              <h3 className="text-base font-semibold text-cyan-300 mb-2">מקורות</h3>
              <ol className="list-decimal list-inside space-y-1 text-sm">
                {unique.map(src => (
                  <li key={src.uri}>
                    <a href={src.uri} target="_blank" rel="noopener noreferrer"
                       className="text-cyan-400 hover:text-cyan-200 hover:underline transition">
                      {src.title || src.uri}
                    </a>
                  </li>
                ))}
              </ol>
            </div>
          )}

          {/* QA */}
          {qaOpen && (
            <div className="mt-6 pt-6 border-t border-dashed border-slate-600">
              <h4 className="font-semibold text-lg mb-2 text-cyan-400">שאל שאלת המשך:</h4>
              <div ref={qaLogRef}
                   className="space-y-3 max-h-64 overflow-y-auto mb-4 p-2 rounded border border-blue-900/60"
                   style={{ background: 'rgba(2,6,23,0.7)' }}>
                {qaLog.length === 0 && <p className="text-xs text-slate-500 p-2">שאל כל שאלה על הדוח — הסוכן יענה בהקשר שלו.</p>}
                {qaLog.map((item, i) => (
                  <div key={i} className="space-y-2">
                    <div className="rounded-lg border border-indigo-700 px-3 py-2 text-sm text-slate-300"
                         style={{ background: 'rgba(79,70,229,0.2)' }}>
                      <strong>אתה:</strong> {item.q}
                    </div>
                    <div className={`rounded-lg border px-3 py-2 text-sm ${item.error ? 'border-rose-500/50 text-rose-400' : 'border-slate-700 text-slate-300'}`}
                         style={{ background: 'rgba(15,23,42,0.4)' }}>
                      <strong>סוכן מחקר:</strong>{' '}
                      {item.pending && !item.a
                        ? <span className="text-xs text-teal-400 animate-pulse">חושב...</span>
                        : <div className="prose prose-invert max-w-none"
                               dangerouslySetInnerHTML={{ __html: renderMarkdown(item.a, item.sources) }} />}
                    </div>
                  </div>
                ))}
              </div>
              <div className="flex gap-2">
                <input
                  type="text" value={qaText}
                  onChange={e => setQaText(e.target.value)}
                  onKeyDown={e => { if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleQaSubmit() } }}
                  placeholder="הקלד את שאלתך כאן..."
                  autoFocus
                  className="flex-grow bg-slate-900/70 border border-slate-700 rounded-lg px-3 py-2 text-sm text-slate-200 placeholder-slate-500 focus:outline-none focus:border-teal-500 transition"
                  disabled={qaLoading}
                />
                <button
                  onClick={handleQaSubmit} disabled={qaLoading || !qaText.trim()}
                  className="px-4 py-2 rounded-lg text-sm font-bold text-slate-900 disabled:opacity-40 transition"
                  style={{ background: 'linear-gradient(45deg,#2dd4bf,#5eead4)' }}
                >
                  {qaLoading ? 'חושב...' : 'שלח ✨'}
                </button>
              </div>
            </div>
          )}
        </div>

        {/* Footer */}
        <div className="flex-shrink-0 px-6 py-4 border-t border-teal-500/30 flex flex-col gap-3"
             style={{ background: 'rgba(45,212,191,0.04)' }}>
          <div className="flex flex-wrap gap-2 items-center">
            <ActionMenu onAction={onAction} context={context} disabled={busy} />
            <FooterBtn onClick={() => setQaOpen(o => !o)} disabled={isLoading}>❓ שאלת המשך</FooterBtn>
            <FooterBtn onClick={toggleReadAloud} disabled={isLoading || !text} accent>
              {speaking ? '⏹ עצור הקראה' : '🔊 קרא בקול'}
            </FooterBtn>
            {context === 'case' && (
              <FooterBtn onClick={onSimulate} disabled={busy || !text}>🎭 התחל סימולציה</FooterBtn>
            )}
          </div>
          <div className="flex flex-wrap gap-2 items-center">
            <FooterBtn onClick={handleCopy} disabled={!text}>{copied ? '✓ הדוח הועתק' : '📋 העתק דוח'}</FooterBtn>
            <FooterBtn onClick={handlePrint} disabled={!text || isLoading}>🖨 הדפס דוח</FooterBtn>
            {ttsError && <span className="text-xs text-amber-400">{ttsError}</span>}
          </div>
        </div>
      </div>
    </div>
  )
}

function FooterBtn({
  children, onClick, disabled, accent,
}: { children: React.ReactNode; onClick: () => void; disabled?: boolean; accent?: boolean }) {
  return (
    <button onClick={onClick} disabled={disabled}
      className={`text-xs font-semibold px-3 py-1.5 rounded-full border transition disabled:opacity-40 disabled:cursor-not-allowed
        ${accent
          ? 'border-emerald-500/50 text-emerald-300 hover:bg-emerald-500/10'
          : 'border-slate-600 text-slate-300 hover:bg-slate-700/40 hover:text-white'}`}>
      {children}
    </button>
  )
}
