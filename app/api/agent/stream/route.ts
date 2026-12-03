import { NextRequest } from 'next/server'
import { createServerSupabaseClient, createAdminSupabaseClient } from '@/lib/supabase/server'
import { runClaudeAgentStream } from '@/lib/claude/agent'
import { callClaudeExtract } from '@/lib/claude/client'
import { ACTION_PROMPTS } from '@/lib/claude/prompts'
import { processDocument } from '@/lib/claude/chunker'
import { logAgentAction } from '@/lib/agent/logger'
import { agentRatelimit } from '@/lib/agent/ratelimit'
import { ALLOWED_ACTIONS, type AgentRequest, type Source, type SourcePreferences } from '@/types'

// ============================================================
// POST /api/agent/stream — Streaming SSE endpoint
// Claude opus-4-6 עם adaptive thinking + tool use לDB
// ============================================================

const enc = new TextEncoder()

function sseEvent(data: object): Uint8Array {
  return enc.encode(`data: ${JSON.stringify(data)}\n\n`)
}

// הנחיות מקורות לפי תיבות הסימון בממשק (ממשלתי / חדשות / פורומים)
function buildSourceGuidance(prefs?: SourcePreferences): string {
  if (!prefs) return ''
  const lines: string[] = []
  if (prefs.gov)    lines.push('- תן עדיפות עליונה למקורות ממשלתיים (gov.il, רשות המסים, נבו, הכנסת).')
  if (prefs.news)   lines.push('- ניתן לכלול אתרי חדשות כלכליים (גלובס, כלכליסט, TheMarker).')
  if (prefs.forums) lines.push('- ניתן לכלול פורומים מקצועיים — סמן אותם כמקור משני שדורש אימות.')
  else              lines.push('- אל תסתמך על פורומים או תוכן גולשים.')
  return `\n\n## הנחיות מקורות (מהמשתמש)\n${lines.join('\n')}`
}

// Claude מחייב תורות מתחלפות שמתחילות ב-user ומסתיימות ב-assistant
// (ההודעה החדשה של המשתמש מתווספת אחריהן)
function normalizeHistory(history: AgentRequest['history'] = []) {
  const out: Array<{ role: 'user' | 'assistant'; content: string }> = []
  for (const msg of history.slice(-20)) {
    const content = typeof msg?.content === 'string' ? msg.content.substring(0, 20000) : ''
    if (!content.trim()) continue
    const role = msg.role === 'model' ? 'assistant' as const : 'user' as const
    const last = out[out.length - 1]
    if (last && last.role === role) last.content += `\n\n${content}`
    else out.push({ role, content })
  }
  while (out.length && out[0].role !== 'user') out.shift()
  while (out.length && out[out.length - 1].role !== 'assistant') out.pop()
  return out
}

export async function POST(req: NextRequest) {
  const ip = req.headers.get('x-forwarded-for') ?? 'unknown'
  let userId = ''
  let caseId = ''

  const stream = new ReadableStream({
    async start(controller) {
      const send = (data: object) => {
        try { controller.enqueue(sseEvent(data)) } catch { /* client disconnected */ }
      }

      try {
        // ── 1. Auth ────────────────────────────────────────
        const supabase = await createServerSupabaseClient()
        const { data: { user }, error: authError } = await supabase.auth.getUser()
        if (authError || !user) { send({ error: 'Unauthorized', done: true }); controller.close(); return }
        userId = user.id

        // ── 2. Rate Limit ──────────────────────────────────
        const { success } = await agentRatelimit.limit(userId)
        if (!success) { send({ error: 'יותר מדי בקשות. נסה שוב בעוד דקה.', done: true }); controller.close(); return }

        // ── 3. Validate Input ──────────────────────────────
        const body: AgentRequest = await req.json()
        const { query, actionType, caseId: reqCaseId, history = [], sourcePreferences } = body

        if (!query || typeof query !== 'string' || query.length > 60000) {
          send({ error: 'שאילתה לא תקינה', done: true }); controller.close(); return
        }
        if (!ALLOWED_ACTIONS.includes(actionType)) {
          send({ error: 'סוג פעולה לא מורשה', done: true }); controller.close(); return
        }

        // ── 4. Authorization ───────────────────────────────
        const adminClient = createAdminSupabaseClient()

        if (reqCaseId) {
          const { data: caseData } = await adminClient
            .from('cases').select('id').eq('id', reqCaseId).eq('user_id', userId).single()
          if (!caseData) { send({ error: 'Forbidden', done: true }); controller.close(); return }
          caseId = reqCaseId
        } else {
          const { data: newCase } = await adminClient
            .from('cases')
            .insert({
              user_id:   userId,
              title:     query.substring(0, 80).trim() || 'תיק חדש',
              status:    'open',
              case_type: actionType === 'analyze' ? 'document' : actionType === 'simulation' ? 'simulation' : 'research',
            })
            .select('id').single()
          if (!newCase) { send({ error: 'שגיאה ביצירת תיק', done: true }); controller.close(); return }
          caseId = newCase.id
          send({ caseId })
        }

        // ── 5. Chunking ────────────────────────────────────
        let processedQuery = query
        if (actionType === 'analyze' && query.split(/\s+/).length > 5000) {
          send({ status: 'מפצל מסמך גדול לחלקים...' })
          const { processedText, chunkCount } = await processDocument(query)
          processedQuery = processedText
          send({ status: `המסמך עובד ב-${chunkCount} חלקים. מנתח...` })
        }

        // ── 6. Build Prompt ────────────────────────────────
        const promptConfig = ACTION_PROMPTS[actionType]
        // סימולציה עם היסטוריה = תגובת המשתמש לפקיד השומה (המשך דיון)
        const isSimulationTurn = actionType === 'simulation' && history.length > 0
        const userMessage = isSimulationTurn
          ? processedQuery
          : promptConfig.buildUserMessage(processedQuery, query)

        const claudeHistory = normalizeHistory(history)

        // ── 7. Stream from Claude Agent ────────────────────
        let fullText     = ''
        let sources:      Source[] = []
        let inputTokens  = 0
        let outputTokens = 0

        send({ status: 'מקבל תגובה...' })

        const systemInstruction = actionType === 'research' || actionType === 'followup'
          ? promptConfig.system + buildSourceGuidance(sourcePreferences)
          : promptConfig.system

        if (actionType === 'extract') {
          // פלט מובנה מבוסס tool_use: תמיד JSON תקין לפי הסכמה
          const r = await callClaudeExtract(processedQuery)
          fullText = JSON.stringify(r.data)
          inputTokens = r.inputTokens
          outputTokens = r.outputTokens
          send({ text: fullText })
        } else
        for await (const chunk of runClaudeAgentStream({
          systemInstruction,
          userMessage,
          history:     actionType === 'followup' || isSimulationTurn ? claudeHistory : [],
          useThinking: promptConfig.useThinking,
        })) {
          if (chunk.text) {
            fullText += chunk.text
            send({ text: chunk.text })
          }
          if (chunk.toolCall) {
            send({ status: chunk.toolCall })
          }
          if (chunk.done) {
            inputTokens  = chunk.inputTokens  ?? 0
            outputTokens = chunk.outputTokens ?? 0
          }
        }

        // ── 8. Save to DB ──────────────────────────────────
        await Promise.all([
          adminClient.from('conversations').insert({
            case_id: caseId, role: 'user',
            content: query.substring(0, 10000), sources: [],
            action_type: actionType, token_count: inputTokens,
          }),
          adminClient.from('conversations').insert({
            case_id: caseId, role: 'model',
            content: fullText, sources,
            action_type: actionType, token_count: outputTokens,
          }),
          adminClient.from('cases').update({ updated_at: new Date().toISOString() }).eq('id', caseId),
        ])

        // ── 9. Audit Log ───────────────────────────────────
        await logAgentAction({ userId, caseId, actionType, inputTokens, outputTokens, success: true, ipAddress: ip })

        // ── 10. Final event ────────────────────────────────
        send({ done: true, sources, caseId, inputTokens, outputTokens })
        controller.close()

      } catch (err: unknown) {
        const error = err as Error
        console.error('[Stream API] Error:', error.message)
        if (userId) await logAgentAction({ userId, caseId: caseId || undefined, actionType: 'unknown', success: false, errorMessage: error.message, ipAddress: ip })
        try { controller.enqueue(sseEvent({ error: error.message || 'שגיאת שרת', done: true })); controller.close() } catch { /* already closed */ }
      }
    },
  })

  return new Response(stream, {
    headers: {
      'Content-Type':                'text/event-stream',
      'Cache-Control':               'no-cache, no-transform',
      'Connection':                  'keep-alive',
      'X-Accel-Buffering':           'no',
      'Access-Control-Allow-Origin': process.env.NEXT_PUBLIC_APP_URL ?? '*',
    },
  })
}
