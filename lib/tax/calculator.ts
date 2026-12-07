/**
 * מחשבון מס ליחיד — שנת המס לפי tax_data.json של הסקיל (מקור אמת יחיד, אומת מול נוסח החוק).
 * אותם נתונים ואותה לוגיקה כמו skills/israeli-tax-solver/scripts/calc.py (income-tax / ni / pension).
 *
 *  מס הכנסה — סעיף 121; מס יסף — 121ב (3% מעל הסף); נקודת זיכוי — 33א;
 *  פנסיה שכיר — זיכוי 35% (45א) על עד 7% מהשכר המבוטח עד התקרה;
 *  פנסיה עצמאי — ניכוי עד 11% (47) + זיכוי 35% על עד 5.5% (45א), עד ההכנסה המזכה;
 *  ביטוח לאומי ובריאות — לפי שיעורי השנה והתקרה; עצמאי — 52% מדמי הביטוח הלאומי מותרים בניכוי (47א).
 */
import TAX from '@/skills/israeli-tax-solver/scripts/tax_data.json'

type Bracket = { upTo: number; rate: number }

const IT = TAX.income_tax
const NI = TAX.national_insurance
const P  = TAX.pension

export const TAX_YEAR: number = TAX._meta.tax_year
export const DATA_VERIFIED_AS_OF: string = TAX._meta.verified_as_of
export const VAT_RATE: number = TAX.vat.rate
export const CREDIT_POINT_VALUE: number = IT.credit_point_annual
const SURTAX_THRESHOLD: number = IT.surtax.threshold_annual
const SURTAX_RATE: number = IT.surtax.rate_general

const BRACKETS: Bracket[] = IT.brackets_annual.map(b => ({ upTo: b.up_to ?? Infinity, rate: b.rate }))

export interface TaxInput {
  annualIncome:   number
  employeeType:   'employee' | 'self_employed'
  creditPoints:   number
  pensionPercent: number   // % הפקדת העובד (שכיר) / % הפקדה מההכנסה (עצמאי)
  includeVAT:     boolean
  vatableRevenue: number   // מחזור חייב מע"מ (עצמאי)
}

export interface TaxResult {
  grossIncome:        number
  pensionDeduction:   number   // ניכוי לפי 47 (עצמאי) + ניכוי 52% מדמי ב"ל (47א)
  pensionCredit:      number   // זיכוי לפי 45א
  pensionTaxSaving:   number
  taxableIncome:      number
  incomeTaxGross:     number
  creditReduction:    number
  surtax:             number
  incomeTaxNet:       number
  nationalInsurance:  number
  healthInsurance:    number
  totalDeductions:    number
  netIncome:          number
  effectiveRate:      number
  marginalRate:       number
  vatAmount:          number
  brackets:           Array<{ rate: number; amount: number; tax: number }>
  monthlyNet:         number
}

// ── Main calculator ──────────────────────────────────────

export function calculateTax(input: TaxInput): TaxResult {
  const { annualIncome, employeeType, creditPoints, pensionPercent, includeVAT, vatableRevenue } = input
  const income = Math.max(0, annualIncome)
  const pct = Math.max(0, pensionPercent) / 100
  const selfEmployed = employeeType === 'self_employed'

  // ביטוח לאומי + בריאות (חודשי, עד התקרה)
  const monthly = Math.min(income / 12, NI.max_insurable_monthly)
  const reducedPart = Math.min(monthly, NI.reduced_threshold_monthly)
  const fullPart = Math.max(0, monthly - NI.reduced_threshold_monthly)
  const rates = selfEmployed ? NI.self_employed : NI.employee
  const nationalInsurance = 12 * (reducedPart * rates.reduced.ni + fullPart * rates.full.ni)
  const healthInsurance   = 12 * (reducedPart * rates.reduced.health + fullPart * rates.full.health)

  // פנסיה
  let pensionDeduct = 0
  let pensionCredit = 0
  if (selfEmployed) {
    const deposit = income * pct
    const base = Math.min(income, P.self_employed_qualifying_income_cap_annual)
    pensionDeduct = Math.min(deposit, base * P.self_deduction_rate)
    const rest = deposit - pensionDeduct
    pensionCredit = Math.min(rest, base * P.self_credit_rate) * P.credit_pct
  } else {
    const insured = Math.min(income, P.employee_insured_salary_cap_monthly * 12)
    pensionCredit = insured * Math.min(pct, 0.07) * P.credit_pct
  }
  const niDeduction = selfEmployed ? nationalInsurance * 0.52 : 0   // 47א

  const taxableIncome = Math.max(0, income - pensionDeduct - niDeduction)
  const { tax: incomeTaxGross, brackets } = calcBracketed(taxableIncome, BRACKETS)
  const creditReduction = Math.min(incomeTaxGross, creditPoints * CREDIT_POINT_VALUE)
  const surtax = Math.max(0, taxableIncome - SURTAX_THRESHOLD) * SURTAX_RATE
  const incomeTaxNet = Math.max(0, incomeTaxGross - creditReduction - pensionCredit) + surtax

  // חיסכון המס מהפקדת הפנסיה (השוואה ללא הפקדה)
  const noPension = Math.max(0, calcBracketed(Math.max(0, income - niDeduction), BRACKETS).tax - creditReduction)
    + Math.max(0, income - niDeduction - SURTAX_THRESHOLD) * SURTAX_RATE
  const pensionTaxSaving = Math.max(0, noPension - incomeTaxNet)

  const totalDeductions = incomeTaxNet + nationalInsurance + healthInsurance
  const netIncome = income - totalDeductions
  const effectiveRate = income > 0 ? (totalDeductions / income) * 100 : 0
  const marginalRate = (getMarginalRate(taxableIncome) + (taxableIncome > SURTAX_THRESHOLD ? SURTAX_RATE : 0)) * 100

  const vatAmount = includeVAT && vatableRevenue > 0 ? vatableRevenue * VAT_RATE : 0

  return {
    grossIncome: income,
    pensionDeduction: pensionDeduct + niDeduction,
    pensionCredit,
    pensionTaxSaving,
    taxableIncome,
    incomeTaxGross,
    creditReduction,
    surtax,
    incomeTaxNet,
    nationalInsurance,
    healthInsurance,
    totalDeductions,
    netIncome,
    effectiveRate,
    marginalRate,
    vatAmount,
    brackets,
    monthlyNet: netIncome / 12,
  }
}

// ── Helpers ──────────────────────────────────────────────

function calcBracketed(income: number, brackets: Bracket[]) {
  let tax = 0
  let prev = 0
  const breakdown: Array<{ rate: number; amount: number; tax: number }> = []
  for (const b of brackets) {
    if (income <= prev) break
    const amount = Math.min(income, b.upTo) - prev
    const bracketTax = amount * b.rate
    if (amount > 0) breakdown.push({ rate: b.rate * 100, amount, tax: bracketTax })
    tax += bracketTax
    prev = b.upTo
  }
  return { tax, brackets: breakdown }
}

function getMarginalRate(income: number): number {
  for (const b of BRACKETS) if (income <= b.upTo) return b.rate
  return BRACKETS[BRACKETS.length - 1].rate
}

export function formatILS(n: number): string {
  return new Intl.NumberFormat('he-IL', { style: 'currency', currency: 'ILS', maximumFractionDigits: 0 }).format(n)
}

export const PRESETS = [
  { label: 'שכיר ממוצע',         income: 156_000, type: 'employee'      as const, credits: 2.25, pension: 6 },
  { label: 'מהנדס / מנהל',       income: 360_000, type: 'employee'      as const, credits: 2.25, pension: 7 },
  { label: 'עצמאי קטן',          income: 120_000, type: 'self_employed' as const, credits: 2.25, pension: 5 },
  { label: 'יועץ / פרילנסר',     income: 300_000, type: 'self_employed' as const, credits: 2.25, pension: 16.5 },
  { label: 'הורה יחיד + 2 ילדים', income: 180_000, type: 'employee'      as const, credits: 5.75, pension: 6 },
]
