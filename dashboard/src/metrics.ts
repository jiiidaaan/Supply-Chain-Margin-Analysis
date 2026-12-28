// Every number on the dashboard is worked out here. No React, so the tests can run it directly.

export type Order = {
  month: string; product: string; name: string; category: string; segment: string; country: string
  carrier: string; mode: string; status: 'Completed' | 'Pending' | 'Cancelled'
  revenue: number; profit: number; discount: number; daysLate: number
}
export type Purchase = {
  placed: string; due: string; supplier: string; name: string; region: string; preferred: string
  cost: number; daysLate: number
}
export type Data = { orders: Order[]; purchases: Purchase[] }
export type Filters = Record<string, string>

export const DEFAULT_MONTH = '2024-03' // the last month complete for all six metrics
export const LAST_SUPPLIER_MONTH = '2024-03' // purchase orders stop partway through the next month
export const FEW_ORDERS = 5

/** '2024-03' moved by a number of months. */
function shift(month: string, by: number) {
  const [y, m] = month.split('-').map(Number)
  const n = y * 12 + m - 1 + by
  return `${Math.floor(n / 12)}-${String((n % 12) + 1).padStart(2, '0')}`
}
export const yearBefore = (month: string) => shift(month, -12)
export const lastTwelve = (month: string) => Array.from({ length: 12 }, (_, i) => shift(month, i - 11))
export const MONTHS = Array.from({ length: 20 }, (_, i) => shift('2023-01', i)) // to August 2024: September is incomplete

export function load(json: string): Data {
  const raw = JSON.parse(json) as Record<string, { columns: string[]; rows: unknown[][] }>
  const rows = (name: string) =>
    raw[name].rows.map((r) => Object.fromEntries(raw[name].columns.map((c, i) => [c, r[i]])) as Record<string, string>)
  const byId = (name: string) => new Map(rows(name).map(({ id, ...rest }) => [id, rest]))
  const products = byId('products')
  const suppliers = byId('suppliers')
  return {
    orders: rows('orders').map((o) => ({ ...o, ...products.get(o.product) }) as unknown as Order),
    purchases: rows('purchases').map((p) => ({ ...p, ...suppliers.get(p.supplier) }) as unknown as Purchase),
  }
}

/** Keep the rows that match every filter. A filter whose field a table lacks leaves that table alone. */
export function filterData(data: Data, filters: Filters): Data {
  const keep = <T extends object>(rows: T[]) =>
    rows.filter((r) => Object.entries(filters).every(([k, v]) => !(k in r) || r[k as keyof T] === v))
  return { orders: keep(data.orders), purchases: keep(data.purchases) }
}

const sum = <T>(rows: T[], f: (r: T) => number) => rows.reduce((t, r) => t + f(r), 0)
const ratio = (top: number, bottom: number) => (bottom ? top / bottom : null)
const share = <T>(rows: T[], test: (r: T) => boolean) => ratio(rows.filter(test).length, rows.length)
const mean = <T>(rows: T[], f: (r: T) => number) => ratio(sum(rows, f), rows.length)

const ordersIn = (d: Data, months: string[]) => d.orders.filter((o) => months.includes(o.month))
const completedIn = (d: Data, months: string[]) => ordersIn(d, months).filter((o) => o.status === 'Completed')
const dueIn = (d: Data, months: string[]) => d.purchases.filter((p) => months.includes(p.due))
const onTime = (r: { daysLate: number }) => r.daysLate === 0
const isLate = (r: { daysLate: number }) => r.daysLate > 0
export const isLoss = (o: Order) => o.status === 'Completed' && o.profit < 0

export type Measure = (d: Data, months: string[]) => number | null
/** Supplier figures are unknown, not zero, once the months run past the purchase order data. */
const supplier = (f: Measure): Measure => (d, months) =>
  months.some((m) => m > LAST_SUPPLIER_MONTH) ? null : f(d, months)

export type Metric = {
  label: string
  unit: 'amount' | 'rate' | 'count' | 'days'
  measure: Measure
  target?: number
  higherIsBetter?: boolean
  note?: string
}

export const METRICS = {
  revenue: {
    label: 'Revenue', unit: 'amount', target: 420_000, higherIsBetter: true,
    measure: (d, m) => sum(completedIn(d, m), (o) => o.revenue),
  },
  margin: {
    label: 'Margin', unit: 'rate', target: 0.38, higherIsBetter: true,
    measure: (d, m) => ratio(sum(completedIn(d, m), (o) => o.profit), sum(completedIn(d, m), (o) => o.revenue)),
  },
  onTimeShipping: {
    label: 'On-time shipping rate', unit: 'rate', target: 0.9, higherIsBetter: true,
    measure: (d, m) => share(ordersIn(d, m), onTime),
  },
  cancellations: {
    label: 'Cancellation rate', unit: 'rate', target: 0.04, higherIsBetter: false,
    measure: (d, m) => share(ordersIn(d, m), (o) => o.status === 'Cancelled'),
  },
  supplierOnTime: {
    label: 'Supplier on-time delivery rate', unit: 'rate', target: 0.85, higherIsBetter: true,
    measure: supplier((d, m) => share(dueIn(d, m), onTime)),
  },
  spend: {
    label: 'Procurement spend', unit: 'amount', target: 25_000, higherIsBetter: false,
    measure: supplier((d, m) => sum(d.purchases.filter((p) => m.includes(p.placed)), (p) => p.cost)),
  },
  averageDiscount: {
    label: 'Average discount', unit: 'rate', note: 'Completed orders',
    measure: (d, m) => mean(completedIn(d, m), (o) => o.discount),
  },
  lossOrders: {
    label: 'Loss-making orders', unit: 'count', note: 'Completed orders sold below cost',
    measure: (d, m) => ordersIn(d, m).filter(isLoss).length,
  },
  shippingDaysLate: {
    label: 'Average days late', unit: 'days', note: 'Late orders only',
    measure: (d, m) => mean(ordersIn(d, m).filter(isLate), (o) => o.daysLate),
  },
  orderCount: {
    label: 'Order count', unit: 'count', note: 'All orders, whatever their status',
    measure: (d, m) => ordersIn(d, m).length,
  },
  supplierDaysLate: {
    label: 'Average days late', unit: 'days', note: 'Late purchase orders only',
    measure: supplier((d, m) => mean(dueIn(d, m).filter(isLate), (p) => p.daysLate)),
  },
  purchasesDue: {
    label: 'Purchase orders due', unit: 'count', note: 'Planned to arrive this month',
    measure: supplier((d, m) => dueIn(d, m).length),
  },
} satisfies Record<string, Metric>
export type MetricKey = keyof typeof METRICS

export type Status = 'On track' | 'Watch' | 'Off track'
export function statusOf({ target, higherIsBetter }: Metric, value: number | null): Status | null {
  if (value === null || target === undefined) return null
  const miss = higherIsBetter ? target - value : value - target
  if (miss <= 0) return 'On track'
  return miss <= target * 0.1 * (1 + 1e-9) ? 'Watch' : 'Off track' // the nudge absorbs floating-point error at the edge
}

function groupBy<T>(rows: T[], key: (r: T) => string) {
  const groups = new Map<string, T[]>()
  for (const r of rows) {
    const group = groups.get(key(r))
    if (group) group.push(r)
    else groups.set(key(r), [r])
  }
  return groups
}

/** One metric per group over the 12 months to `month`, highest first. */
export function breakdown(data: Data, table: keyof Data, field: string, metric: MetricKey, month: string) {
  const groups = groupBy<Order | Purchase>(data[table], (r) => r[field as keyof (Order | Purchase)] as string)
  return [...groups]
    .map(([name, rows]) => ({
      name,
      value: METRICS[metric].measure({ orders: [], purchases: [], [table]: rows }, lastTwelve(month)),
    }))
    .filter((r): r is { name: string; value: number } => r.value !== null)
    .sort((a, b) => b.value - a.value)
}

/** Products by profit over the 12 months to `month`, lowest first. */
export function productRanking(data: Data, month: string) {
  return [...groupBy(completedIn(data, lastTwelve(month)), (o) => o.product)]
    .map(([id, rows]) => {
      const revenue = sum(rows, (o) => o.revenue)
      const profit = sum(rows, (o) => o.profit)
      return { id, name: rows[0].name, category: rows[0].category, revenue, profit, margin: ratio(profit, revenue) }
    })
    .sort((a, b) => a.profit - b.profit)
}

/** Suppliers over the 12 months to `month`, lowest on-time rate first; those with few orders go last. Null without data. */
export function supplierTable(data: Data, month: string) {
  if (month > LAST_SUPPLIER_MONTH) return null
  const months = lastTwelve(month)
  const active = data.purchases.filter((p) => months.includes(p.due) || months.includes(p.placed))
  return [...groupBy(active, (p) => p.supplier)]
    .map(([id, purchases]) => {
      const d = { orders: [], purchases }
      const due = dueIn(d, months).length
      return {
        id, name: purchases[0].name, region: purchases[0].region, due, few: due < FEW_ORDERS,
        onTime: METRICS.supplierOnTime.measure(d, months), spend: METRICS.spend.measure(d, months),
      }
    })
    .sort((a, b) => Number(a.few) - Number(b.few) || (a.onTime ?? 2) - (b.onTime ?? 2) || a.id.localeCompare(b.id))
}
