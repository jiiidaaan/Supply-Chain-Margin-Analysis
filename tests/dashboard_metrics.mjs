// Prints what dashboard/src/metrics.ts works out, for test_dashboard.py to compare with the raw data.
import { readFileSync } from 'node:fs'
import * as m from '../dashboard/src/metrics.ts'

const data = m.load(readFileSync(new URL('../dashboard/src/data.json', import.meta.url), 'utf8'))
const { filters, statuses } = JSON.parse(readFileSync(0, 'utf8'))
const all = (d, months) => Object.fromEntries(Object.entries(m.METRICS).map(([k, x]) => [k, x.measure(d, months)]))

console.log(JSON.stringify({
  months: m.MONTHS,
  defaultMonth: m.DEFAULT_MONTH,
  monthly: Object.fromEntries(m.MONTHS.map((x) => [x, all(data, [x])])),
  windows: Object.fromEntries(m.MONTHS.map((x) => [x, all(data, m.lastTwelve(x))])),
  yearAgo: Object.fromEntries(m.MONTHS.map((x) => [x, m.yearBefore(x)])),
  wholePeriodLosses: data.orders.filter((o) => m.isLoss(o)).length,
  filtered: filters.map((f) => all(m.filterData(data, f), ['2024-03'])),
  statuses: statuses.map(([k, v]) => m.statusOf(m.METRICS[k], v)),
  marginByCategory: m.breakdown(data, 'orders', 'category', 'margin', '2024-03'),
  onTimeByCarrier: m.breakdown(data, 'orders', 'carrier', 'onTimeShipping', '2024-03'),
  onTimeByMode: m.breakdown(data, 'orders', 'mode', 'onTimeShipping', '2024-03'),
  cancellationsByCountry: m.breakdown(data, 'orders', 'country', 'cancellations', '2024-03'),
  onTimeByRegion: m.breakdown(data, 'purchases', 'region', 'supplierOnTime', '2024-03'),
  regionsWithoutData: m.breakdown(data, 'purchases', 'region', 'supplierOnTime', '2024-04'),
  products: m.productRanking(data, '2024-03'),
  suppliers: m.supplierTable(data, '2024-03'),
  suppliersWithoutData: m.supplierTable(data, '2024-04'),
}))
