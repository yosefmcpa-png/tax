'use client'

import { getLocalSession } from '@/lib/auth/local-session'
import { createClient } from '@/lib/supabase/client'
import type { AgentRequest, Source } from '@/types'

// ============================================================
// Client helper — קריאה ל-SSE של הסוכן (Supabase או standalone)
// משותף לצ'אט הראשי ולשאלות ההמשך במודאל
// ============================================================

export interface StreamHandlers {
  onText?:   (chunk: string, full: string) => void
  onStatus?: (status: string) => void
  onCaseId?: (caseId: string) => void
}

export interface StreamResult {
  text:    string
  sources: Source[]
}

export async function streamAgent(
  body: AgentRequest,
  handlers: StreamHandlers = {},
  signal?: AbortSignal,
): Promise<StreamResult> {
  const headers: Record<string, string> = { 'Content-Type': 'application/json' }
  let endpoint = '/api/agent/standalone'

  if (!getLocalSession()) {
    const { data: { session } } = await createClient().auth.getSession()
    if (!session) throw new Error('יש להתחבר מחדש')
    headers['Authorization'] = `Bearer ${session.access_token}`
    endpoint = '/api/agent/stream'
  }

  const res = await fetch(endpoint, { method: 'POST', headers, body: JSON.stringify(body), signal })
  if (!res.ok || !res.body) throw new Error(`שגיאת שרת: ${res.status}`)

  const reader  = res.body.getReader()
  const decoder = new TextDecoder()
  let buffer    = ''
  let fullText  = ''
  let sources: Source[] = []

  while (true) {
    const { done, value } = await reader.read()
    if (done) break

    buffer += decoder.decode(value, { stream: true })
    const lines = buffer.split('\n')
    buffer = lines.pop() ?? ''

    for (const line of lines) {
      if (!line.startsWith('data: ')) continue
      const raw = line.slice(6).trim()
      if (!raw) continue

      let event: Record<string, unknown>
      try { event = JSON.parse(raw) } catch { continue }

      if (event.error) throw new Error(String(event.error))
      if (typeof event.caseId === 'string') handlers.onCaseId?.(event.caseId)
      if (typeof event.status === 'string' && !event.text) handlers.onStatus?.(event.status)
      if (typeof event.toolCall === 'string') handlers.onStatus?.(event.toolCall)
      if (typeof event.text === 'string') {
        fullText += event.text
        handlers.onText?.(event.text, fullText)
      }
      if (event.done) sources = (event.sources as Source[] | undefined) ?? []
    }
  }

  return { text: fullText, sources }
}

/** שליחת תשובה למאמת הסקיל. לעולם לא זורק — כשל מוחזר כ-available:false. */
export async function verifyAnswer(text: string): Promise<import('@/types').Verification> {
  try {
    const res = await fetch('/api/verify', {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text }),
    })
    if (!res.ok) return { available: false, error: `HTTP ${res.status}` }
    return await res.json()
  } catch (e) {
    return { available: false, error: (e as Error).message }
  }
}
