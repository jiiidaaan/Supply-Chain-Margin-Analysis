import { yearBefore, type Metric } from './metrics'

const NAMES = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const LONG = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December']
const parts = (month: string) => month.split('-').map(Number)
export const shortMonth = (month: string) => `${NAMES[parts(month)[1] - 1]} ${parts(month)[0]}`
export const longMonth = (month: string) => `${LONG[parts(month)[1] - 1]} ${parts(month)[0]}`
export const monthName = (month: string) => LONG[parts(month)[1] - 1]

export const whole = (n: number) => Math.round(n).toLocaleString('en-US')
export const percent = (n: number) => `${(n * 100).toFixed(1)}%`
const thousands = (n: number) => `${(n / 1000).toFixed(1)}k`

export function formatValue(unit: Metric['unit'], value: number | null) {
  if (value === null) return 'No data'
  if (unit === 'amount') return thousands(value)
  if (unit === 'rate') return percent(value)
  return unit === 'days' ? value.toFixed(1) : whole(value)
}

export function formatTarget({ unit, target, higherIsBetter }: Metric) {
  if (target === undefined) return ''
  const value = unit === 'amount' ? `${target / 1000}k` : `${Math.round(target * 100)}%`
  return `${value} or ${higherIsBetter ? 'more' : 'less'}`
}

/** The change from the same month last year: % for amounts, percentage points for rates, plain numbers otherwise. */
export function formatChange(unit: Metric['unit'], now: number | null, before: number | null, month: string) {
  if (now === null || before === null || (unit === 'amount' && before === 0)) return null
  const [change, suffix] =
    unit === 'amount' ? [(now / before - 1) * 100, '%'] : unit === 'rate' ? [(now - before) * 100, ' pts'] : [now - before, '']
  const size = unit === 'count' ? whole(Math.abs(change)) : Math.abs(change).toFixed(1)
  const versus = `vs ${shortMonth(yearBefore(month))}`
  return Number(size.replaceAll(',', '')) === 0 ? `No change ${versus}` : `${change > 0 ? '+' : '−'}${size}${suffix} ${versus}`
}
