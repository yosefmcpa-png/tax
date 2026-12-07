'use client'

import { useCallback, useEffect, useRef, useState } from 'react'
import { useCaseStore, ACTION_LOADING_TEXT } from '@/store/caseStore'
import { ActionType, AgentRequest, ConversationMessage, UIMessage } from '@/types'
import MessageBubble from './MessageBubble'
import InputBar from './InputBar'
import DocumentCard from './DocumentCard'
import AnalysisModal from '@/components/modals/AnalysisModal'
import { streamAgent, verifyAnswer } from '@/lib/client/agent-stream'
import { extractDataToMarkdown } from '@/lib/client/extract-format'

// בקשה אחרונה שנשלחה לצ'אט — לצורך "נסה שוב"
interface LastRequest { query: string; actionType: ActionType; opts: SendOpts }
interface SendOpts { userBubble?: string; withHistory?: boolean }

export default function ChatInterface() {
  const {
    messages, addMessage, updateMessage, clearMessages,
    isLoading, setIsLoading,
    activeCaseId, setActiveCaseId,
    modalContent, setModalContent,
    sourceGov, sourceNews, sourceForums,
    simulationMode, setSimulationMode,
  } = useCaseStore()

  const scrollRef      = useRef<HTMLDivElement>(null)
  const abortRef       = useRef<AbortController | null>(null)
  const lastRequestRef = useRef<LastRequest | null>(null)
  // הטקסט המלא של המסמך האחרון שנותח (הבועה מציגה תצוגה מקדימה בלבד) — לצורך "חלץ נתונים"
  const lastDocumentRef = useRef<string | null>(null)
  const [toolStatus, setToolStatus]   = useState<string>('')
  const [docCardOpen, setDocCardOpen] = useState(false)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages, toolStatus])

  const buildHistory = useCallback((): ConversationMessage[] =>
    messages
      .filter(m => !m.isLoading && !m.error && m.content)
      .slice(-12)
      .map(m => ({ role: m.role, content: m.content })),
  [messages])

  const sourcePreferences = { gov: sourceGov, news: sourceNews, forums: sourceForums }

  // ── Chat request: מחקר / ניתוח / המשך / סימולציה — התגובה מוצגת בצ'אט ──
  const sendToChat = useCallback(async (
    query: string,
    actionType: ActionType,
    opts: SendOpts = {},
  ) => {
    if (isLoading) return

    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller
    lastRequestRef.current = { query, actionType, opts }

    const history = opts.withHistory ? buildHistory() : []

    if (opts.userBubble !== '') {
      addMessage({ role: 'user', content: opts.userBubble ?? query, actionType })
    }
    const placeholderId = addMessage({
      role: 'model', content: ACTION_LOADING_TEXT[actionType] ?? 'מעבד...', isLoading: true, actionType,
    })

    setIsLoading(true)
    setToolStatus('')

    const body: AgentRequest = {
      query, actionType, history, sourcePreferences,
      caseId: activeCaseId ?? undefined,
    }

    try {
      let started = false
      const { text, sources } = await streamAgent(body, {
        onCaseId: id => { if (!activeCaseId) setActiveCaseId(id) },
        onStatus: s  => {
          setToolStatus(s)
          if (!started) updateMessage(placeholderId, { content: s, isLoading: true })
        },
        onText: (_chunk, full) => {
          if (!started) { started = true; setToolStatus('') }
          updateMessage(placeholderId, { content: full, isLoading: false })
        },
      }, controller.signal)

      updateMessage(placeholderId, {
        content: text || 'לא התקבלה תגובה מהסוכן.',
        sources, isLoading: false, error: !text,
        verification: text ? 'pending' : undefined,
      })
      // אימות אוטומטי של התשובה במאמת הסקיל (ציטוטים, סעיפים מבוטלים, פרמטרים לפי שנה, פסיקה/חוזרים)
      if (text) verifyAnswer(text).then(v => updateMessage(placeholderId, { verification: v }))
    } catch (err: unknown) {
      if ((err as { name?: string }).name === 'AbortError') {
        updateMessage(placeholderId, { content: 'הבקשה הופסקה.', isLoading: false, error: true })
        return
      }
      updateMessage(placeholderId, {
        content: `אירעה שגיאה: ${(err as Error).message}`, isLoading: false, error: true,
      })
    } finally {
      if (abortRef.current === controller) {
        setIsLoading(false)
        setToolStatus('')
      }
    }
  }, [isLoading, activeCaseId, buildHistory, addMessage, updateMessage,
      setIsLoading, setActiveCaseId, sourcePreferences])

  // ── Modal action: התוצאה נזרמת ישירות לתוך המודאל ──
  const runModalAction = useCallback(async (
    actionType: ActionType,
    contextText: string,
    docContext: 'case' | 'document',
  ) => {
    if (isLoading) return

    let query = contextText
    if (actionType === 'extract') {
      const doc = lastDocumentRef.current
      if (!doc) {
        setModalContent({ title: getModalTitle(actionType), text: 'לא נמצא המסמך המקורי לחילוץ נתונים.', sources: [], error: true, context: docContext })
        return
      }
      query = doc
    } else if (actionType === 'compare') {
      const original = findOriginalQuery(messages)
      if (original) query = `שאילתה מקורית: "${original}"\n\n${contextText}`
    }

    abortRef.current?.abort()
    const controller = new AbortController()
    abortRef.current = controller

    const title = getModalTitle(actionType)
    setModalContent({ title, text: '', sources: [], isLoading: true, actionType, context: docContext })
    setIsLoading(true)
    setToolStatus('')

    try {
      const { text, sources } = await streamAgent(
        { query, actionType, sourcePreferences, caseId: activeCaseId ?? undefined },
        {
          onStatus: s => setToolStatus(s),
          onText:   (_c, full) => {
            if (actionType !== 'extract') {
              setModalContent({ title, text: full, sources: [], isLoading: true, actionType, context: docContext })
            }
          },
        },
        controller.signal,
      )
      const finalText = actionType === 'extract' ? extractDataToMarkdown(text) : text
      setModalContent({ title, text: finalText || 'לא התקבלה תגובה.', sources, actionType, context: docContext, error: !finalText })
    } catch (err: unknown) {
      if ((err as { name?: string }).name === 'AbortError') return
      setModalContent({
        title, text: `שגיאה בביצוע הפעולה: ${(err as Error).message}`,
        sources: [], error: true, actionType, context: docContext,
      })
    } finally {
      if (abortRef.current === controller) {
        setIsLoading(false)
        setToolStatus('')
      }
    }
  }, [isLoading, messages, activeCaseId, setModalContent, setIsLoading, sourcePreferences])

  // ── Input handlers ──
  const handleSubmit = (q: string) => {
    if (simulationMode) {
      sendToChat(q, 'simulation', { withHistory: true })
    } else if (lastValidModel(messages)) {
      sendToChat(q, 'followup', { withHistory: true })
    } else {
      sendToChat(q, 'research')
    }
  }

  const handleDocumentAnalyze = (docText: string) => {
    setDocCardOpen(false)
    setSimulationMode(false)
    lastDocumentRef.current = docText
    const preview = docText.length > 400 ? `${docText.substring(0, 400)}…` : docText
    sendToChat(docText, 'analyze', { userBubble: `📄 **ניתוח מסמך** (${docText.length.toLocaleString('he-IL')} תווים)\n\n${preview}` })
  }

  const startSimulation = (report: string) => {
    setModalContent(null)
    setSimulationMode(true)
    sendToChat(report, 'simulation', { userBubble: '🎭 התחל סימולציית דיון מול פקיד שומה' })
  }

  const retryLast = () => {
    const last = lastRequestRef.current
    if (!last || isLoading) return
    // הסר את זוג ההודעות שנכשל (שאילתה + שגיאה)
    const { messages: cur, setMessages } = useCaseStore.getState()
    const trimmed = [...cur]
    if (trimmed.at(-1)?.error) trimmed.pop()
    if (trimmed.at(-1)?.role === 'user') trimmed.pop()
    setMessages(trimmed)
    setTimeout(() => sendToChat(last.query, last.actionType, last.opts), 0)
  }

  const resetAll = () => {
    abortRef.current?.abort()
    setIsLoading(false)
    setToolStatus('')
    setDocCardOpen(false)
    lastDocumentRef.current = null
    lastRequestRef.current  = null
    clearMessages()
  }

  const lastMsg      = messages.at(-1)
  const lastModelMsg = lastValidModel(messages)
  const lastIsError  = !!lastMsg?.error && !isLoading
  const showActions  = !!lastModelMsg && !isLoading && !lastIsError
  const reportContext: 'case' | 'document' =
    messages.some(m => m.role === 'user' && m.actionType === 'analyze') ? 'document' : 'case'

  const openReport = () => {
    if (!lastModelMsg) return
    setModalContent({
      text: lastModelMsg.content, sources: lastModelMsg.sources ?? [],
      title: 'דוח מחקר', context: reportContext,
    })
  }

  return (
    <div className="relative flex flex-col h-full">

      {/* Chat toolbar */}
      <div className="flex-shrink-0 flex items-center justify-between gap-2 px-4 pt-3">
        <div className="text-xs text-teal-400/80 font-semibold truncate">
          {isLoading ? 'מצב: מעבד...' : simulationMode ? 'מצב: סימולציית דיון' : 'מצב: מוכן לפעולה'}
        </div>
        <div className="flex items-center gap-2">
          {messages.length > 0 && (
            <ToolbarBtn onClick={resetAll}>אתחל</ToolbarBtn>
          )}
          <ToolbarBtn onClick={() => setDocCardOpen(o => !o)} active={docCardOpen}>נתח מסמך</ToolbarBtn>
        </div>
      </div>

      {/* Messages */}
      <div
        ref={scrollRef}
        className="flex-grow overflow-y-auto px-4 pt-4 pb-2"
        style={{
          maskImage:       'linear-gradient(to top, black 92%, transparent 100%)',
          WebkitMaskImage: 'linear-gradient(to top, black 92%, transparent 100%)',
        }}
      >
        {docCardOpen && (
          <DocumentCard onAnalyze={handleDocumentAnalyze} disabled={isLoading} onClose={() => setDocCardOpen(false)} />
        )}
        {messages.length === 0 && !docCardOpen && (
          <WelcomeScreen onOpenDocument={() => setDocCardOpen(true)} />
        )}
        {messages.filter(m => m.content).map(msg => (
          <MessageBubble key={msg.id} message={msg} />
        ))}
      </div>

      {/* Tool activity bar */}
      {toolStatus && (
        <div className="mx-4 mb-1 px-3 py-1.5 rounded-lg bg-teal-900/20 border border-teal-500/20
                        flex items-center gap-2 text-xs text-teal-400/80 animate-pulse">
          <span className="h-1.5 w-1.5 rounded-full bg-teal-400 animate-ping" />
          {toolStatus}
        </div>
      )}

      {/* Contextual actions */}
      {showActions && (
        <div className="px-4 pb-2 flex flex-wrap gap-2 justify-center">
          <ContextBtn label="📊 פתח דוח מלא"   color="teal"   onClick={openReport} />
          <ContextBtn label="⚖️ השוואה לפסיקה" color="indigo" onClick={() => runModalAction('compare', lastModelMsg!.content, reportContext)} />
          <ContextBtn label="⚠️ הערכת סיכונים" color="amber"  onClick={() => runModalAction('risk', lastModelMsg!.content, reportContext)} />
          {simulationMode
            ? <ContextBtn label="🛑 סיים סימולציה" color="purple" onClick={() => setSimulationMode(false)} />
            : <ContextBtn label="🎭 התחל סימולציה" color="purple" onClick={() => startSimulation(lastModelMsg!.content)} />}
          <ContextBtn label="🗒 תיק חדש" color="slate" onClick={resetAll} />
        </div>
      )}
      {lastIsError && lastRequestRef.current && (
        <div className="px-4 pb-2 flex justify-center">
          <ContextBtn label="🔄 נסה שוב" color="amber" onClick={retryLast} />
        </div>
      )}

      {/* Stop button */}
      {isLoading && (
        <div className="px-4 pb-1 flex justify-center">
          <button
            onClick={() => { abortRef.current?.abort(); setIsLoading(false); setToolStatus('') }}
            className="text-xs px-3 py-1 rounded-full border border-rose-500/40
                       text-rose-400 hover:bg-rose-500/10 transition"
          >
            ⏹ עצור
          </button>
        </div>
      )}

      {/* Input */}
      <div className="px-4 pb-4 pt-1 flex-shrink-0">
        <InputBar
          onSubmit={handleSubmit}
          disabled={isLoading}
          placeholder={
            simulationMode       ? 'הגב לפקיד השומה...'
            : messages.length > 0 ? 'שאל שאלת המשך...'
            : 'הזן סוגיית מס — הסוכן יחפש ברשת ויביא מקורות...'
          }
        />
      </div>

      {/* Analysis Modal */}
      {modalContent && (
        <AnalysisModal
          title={modalContent.title}
          text={modalContent.text}
          sources={modalContent.sources}
          isLoading={modalContent.isLoading}
          isError={modalContent.error}
          status={modalContent.isLoading ? toolStatus : ''}
          context={modalContent.context ?? reportContext}
          busy={isLoading}
          onClose={() => {
            if (modalContent.isLoading) { abortRef.current?.abort(); setIsLoading(false); setToolStatus('') }
            setModalContent(null)
          }}
          onAction={(actionType) => runModalAction(actionType, modalContent.text, modalContent.context ?? reportContext)}
          onSimulate={() => startSimulation(modalContent.text)}
        />
      )}
    </div>
  )
}

// ── Helpers ────────────────────────────────────────────────

function lastValidModel(messages: UIMessage[]): UIMessage | undefined {
  return [...messages].reverse().find(m => m.role === 'model' && !m.isLoading && !m.error && m.content)
}

function findOriginalQuery(messages: UIMessage[]): string | null {
  return messages.find(m => m.role === 'user' && m.actionType === 'research')?.content ?? null
}

// ── Welcome Screen ─────────────────────────────────────────
function WelcomeScreen({ onOpenDocument }: { onOpenDocument: () => void }) {
  return (
    <div className="flex flex-col items-center justify-center h-full gap-8 py-12 text-center">
      <div>
        <h2 className="text-3xl font-bold text-teal-400 mb-2"
            style={{ textShadow: '0 0 24px rgba(45,212,191,0.4)' }}>
          The Tax Solver — פותר המס
        </h2>
        <p className="text-slate-400 text-sm">
          מחקר מס אוטונומי — הסוכן מחפש ברשת ומביא מקורות לבד
        </p>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 max-w-2xl w-full px-4">
        <HintCard icon="🌐" title="חיפוש אוטונומי" desc="שאל — הסוכן ימצא את המידע ויצטט מקורות" />
        <HintCard icon="📄" title="ניתוח מסמך"     desc="העלה או הדבק שומה, צו או מכתב מהרשות" />
        <HintCard icon="🎭" title="סימולציית דיון" desc="התאמן מול פקיד שומה וירטואלי" />
      </div>

      <button onClick={onOpenDocument} className="group mt-2">
        <div className="flex items-center gap-3 px-6 py-3 rounded-xl border-2 border-dashed
                        border-teal-500/30 group-hover:border-teal-500/60 group-hover:bg-teal-500/5
                        transition-all">
          <svg className="h-5 w-5 text-teal-400/70" fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
              d="M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12"/>
          </svg>
          <span className="text-sm text-teal-400/80 group-hover:text-teal-300 transition font-medium">
            נתח מסמך רשמי — PDF / TXT או הדבקת טקסט
          </span>
        </div>
      </button>
    </div>
  )
}

function HintCard({ icon, title, desc }: { icon: string; title: string; desc: string }) {
  return (
    <div className="rounded-xl border border-slate-700/50 p-4 text-right bg-slate-800/20
                    hover:bg-slate-800/40 transition">
      <div className="text-2xl mb-2">{icon}</div>
      <div className="text-sm font-semibold text-slate-200 mb-1">{title}</div>
      <div className="text-xs text-slate-500">{desc}</div>
    </div>
  )
}

function ToolbarBtn({ children, onClick, active }: { children: React.ReactNode; onClick: () => void; active?: boolean }) {
  return (
    <button onClick={onClick}
      className={`text-xs font-semibold px-3 py-1 rounded-full border border-teal-400 transition
                  ${active ? 'bg-teal-400/30 text-teal-100' : 'bg-teal-400/10 text-teal-400 hover:bg-teal-400/30 hover:text-teal-100'}`}>
      {children}
    </button>
  )
}

function ContextBtn({
  label, color, onClick,
}: { label: string; color: 'teal' | 'indigo' | 'amber' | 'purple' | 'slate'; onClick: () => void }) {
  const cls = {
    teal:   'border-teal-500/40   text-teal-400   hover:bg-teal-500/10',
    indigo: 'border-indigo-500/40 text-indigo-400 hover:bg-indigo-500/10',
    amber:  'border-amber-500/40  text-amber-400  hover:bg-amber-500/10',
    purple: 'border-purple-500/40 text-purple-400 hover:bg-purple-500/10',
    slate:  'border-slate-600     text-slate-400  hover:bg-slate-700/30',
  }[color]
  return (
    <button onClick={onClick}
      className={`text-xs px-3 py-1.5 rounded-full border transition ${cls}`}>
      {label}
    </button>
  )
}

function getModalTitle(actionType: ActionType): string {
  const titles: Partial<Record<ActionType, string>> = {
    summarize: 'סיכום מנהלים', explain: 'הסבר פשוט',
    email: 'טיוטת מייל ללקוח', risk: 'הערכת סיכונים',
    agenda: 'סדר יום לפגישה', international: 'ניתוח היבטים בינלאומיים',
    predict: 'חיזוי תוצאות אפשריות', checklist: 'רשימת מסמכים ופעולות',
    appeal: 'טיוטת מכתב ערעור', planning: 'המלצות לתכנון מס',
    compare: 'השוואה לפסיקה', extract: 'חילוץ נתונים מהמסמך',
  }
  return titles[actionType] ?? 'ניתוח'
}
