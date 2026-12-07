import { spawn } from 'node:child_process'
import path from 'node:path'
import { SKILL_DIR } from './statute'

// ============================================================
// גשר למאמת הסקיל (scripts/verify_output.py --json)
// מקור אמת יחיד — אותו מאמת שעבר את בדיקת "הצוות האדום".
// בסביבה ללא Python (למשל Vercel Node) מוחזר available:false — והממשק מציג זאת במפורש
// במקום להציג "מאומת" שלא נבדק.
// ============================================================

export interface VerifyItem {
  line?: number
  cite?: string
  law?: string | null
  red?: boolean
  status?: string
  match?: string
  message?: string
  source?: string
  kind?: string
  name?: string
  known?: boolean
}

export interface VerifyResult {
  available: boolean
  ok?: boolean
  year?: number
  cites?: VerifyItem[]
  lint?: VerifyItem[]
  params?: VerifyItem[]
  n_params?: number
  authorities?: VerifyItem[]
  verify_marks?: number
  red?: VerifyItem[]
  error?: string
}

const SCRIPT = path.join(SKILL_DIR, 'scripts', 'verify_output.py')
const PY = process.env.PYTHON_BIN || 'python3'

export function verifyText(text: string, year?: number, timeoutMs = 20_000): Promise<VerifyResult> {
  return new Promise(resolve => {
    const args = ['-I', SCRIPT, '-', '--json', ...(year ? ['--year', String(year)] : [])]
    let out = ''
    let err = ''
    let settled = false
    const done = (r: VerifyResult) => { if (!settled) { settled = true; resolve(r) } }

    let child
    try {
      child = spawn(PY, args, { stdio: ['pipe', 'pipe', 'pipe'] })
    } catch (e) {
      return done({ available: false, error: (e as Error).message })
    }
    const timer = setTimeout(() => { child.kill('SIGKILL'); done({ available: false, error: 'timeout' }) }, timeoutMs)
    child.on('error', e => { clearTimeout(timer); done({ available: false, error: e.message }) })
    child.stdout.on('data', d => { out += d })
    child.stderr.on('data', d => { err += d })
    child.on('close', () => {
      clearTimeout(timer)
      try {
        done({ available: true, ...JSON.parse(out) })
      } catch {
        done({ available: false, error: (err || out).slice(0, 300) || 'no output' })
      }
    })
    child.stdin.end(text, 'utf8')
  })
}
