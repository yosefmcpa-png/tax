'use client'

// ============================================================
// File → text extraction (PDF via pdf.js from CDN, TXT natively)
// pdf.js נטען דינמית פעם אחת — אין צורך ב-<script> ב-layout
// ============================================================

const PDFJS_VERSION = '3.11.174'
const PDFJS_SRC     = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${PDFJS_VERSION}/pdf.min.js`
const PDFJS_WORKER  = `https://cdnjs.cloudflare.com/ajax/libs/pdf.js/${PDFJS_VERSION}/pdf.worker.min.js`

export const MAX_DOC_CHARS = 55000

interface PdfJs {
  GlobalWorkerOptions: { workerSrc: string }
  getDocument: (data: ArrayBuffer) => {
    promise: Promise<{
      numPages: number
      getPage: (n: number) => Promise<{
        getTextContent: () => Promise<{ items: Array<{ str?: string }> }>
      }>
    }>
  }
}

let pdfjsPromise: Promise<PdfJs> | null = null

function loadPdfJs(): Promise<PdfJs> {
  const w = window as unknown as { pdfjsLib?: PdfJs }
  if (w.pdfjsLib) return Promise.resolve(w.pdfjsLib)
  if (pdfjsPromise) return pdfjsPromise

  pdfjsPromise = new Promise<PdfJs>((resolve, reject) => {
    const script   = document.createElement('script')
    script.src     = PDFJS_SRC
    script.async   = true
    script.onload  = () => {
      if (!w.pdfjsLib) { reject(new Error('pdf.js לא נטען')); return }
      w.pdfjsLib.GlobalWorkerOptions.workerSrc = PDFJS_WORKER
      resolve(w.pdfjsLib)
    }
    script.onerror = () => { pdfjsPromise = null; reject(new Error('טעינת pdf.js נכשלה — בדוק חיבור לרשת')) }
    document.head.appendChild(script)
  })
  return pdfjsPromise
}

export async function extractTextFromFile(file: File): Promise<string> {
  let text = ''
  const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
  const isTxt = file.type === 'text/plain'      || file.name.toLowerCase().endsWith('.txt')

  if (isPdf) {
    try {
      const pdfjs = await loadPdfJs()
      const pdf   = await pdfjs.getDocument(await file.arrayBuffer()).promise
      for (let i = 1; i <= pdf.numPages; i++) {
        const page    = await pdf.getPage(i)
        const content = await page.getTextContent()
        text += `--- עמוד ${i} ---\n${content.items.map(it => it.str ?? '').join(' ')}\n\n`
      }
    } catch (e) {
      console.error('PDF extraction error:', e)
      throw new Error('נכשל בקריאת קובץ ה-PDF. ודא שהקובץ תקין.')
    }
  } else if (isTxt) {
    text = await file.text()
  } else {
    throw new Error('פורמט קובץ לא נתמך. אנא העלה PDF או TXT.')
  }

  if (!text.trim()) throw new Error('לא נמצא טקסט בקובץ (ייתכן שזה PDF סרוק ללא שכבת טקסט).')
  if (text.length > MAX_DOC_CHARS) {
    text = text.substring(0, MAX_DOC_CHARS) + '\n\n[הטקסט נחתך עקב מגבלת אורך]'
  }
  return text
}
